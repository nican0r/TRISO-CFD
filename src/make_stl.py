"""Generate the C26 3D spouted-bed geometry (closed cone + column) as an STL.

The vessel inner wall is a surface of revolution built from the (r, z) profile

    (R_t, 0)  --cone--  (R_c, h_cone)  --cylinder--  (R_c, H_dom)

swept around the y-axis.  The cone is closed by a flat cap at y=0 and the
vessel is left open at the top (y=H_dom) where the pressure-outflow BC lives,
which is what MFiX's cut-cell/STL workflow expects for an "internal flow"
region (OUT_STL_VALUE = 1).

Public API:

    build_cone_column_stl_implicit(R_c_m, R_t_m, cone_half_angle_deg, H_dom_m,
                                   dx_sample_m, out_path, top_extend_m) -> Path
        Closed cone + column for a gas point source (no inlet stub), via SDF
        sampling and marching cubes.

The parametric cone-bottom variants are in src/make_stl_c26_apex.py and
src/make_stl_c26_fullface.py; they share the STL writer here.

All lengths SI (m).  Facet normals point INWARD (toward the fluid region),
per MFiX's OUT_STL_VALUE = 1.0 internal-flow convention: the F_AT classifier
in cartesian_grid/intersect.f assigns F_AT < 0 (fluid) to nodes where
dot(vec_to_node, NORM_FACE) > 0, which requires NORM_FACE to point into the
fluid interior.  NETL's shipped tutorials/pic/spouted_bed_3d/geometry_0001.stl
has all sidewall normals with nr < 0 (inward toward the axis), confirming
this convention.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np


# Minimum ||cross(V2-V1, V3-V1)|| magnitude required for a triangle to be
# considered non-degenerate.  MFiX's IS_POINT_INSIDE_FACET
# (get_stl_data.f:2386) computes Inv_denom = 1 / (|V0|^2 * |V1|^2 - (V0.V1)^2)
# = 1 / ||cross||^2 with no guard.  Marching cubes on an SDF whose zero-level
# touches grid points emits "sliver" facets whose two edges are coincident or
# collinear.  Those facets pass MFiX's STL filter when the written normal has
# unit length (|cross| normalized away), then trigger SIGFPE in the barycentric
# check.  Writing [0,0,0] for crosses below this threshold lets MFiX's
# NORM > TOL_STL = 1e-6 filter drop them cleanly.
_CROSS_TOL_M2 = 1.0e-12


def _unit_normal(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Return the unit normal of triangle (a, b, c), right-handed order.

    Returns ``[0, 0, 0]`` for degenerate triangles (|cross| < _CROSS_TOL_M2)
    so downstream STL consumers (MFiX) can filter them via the zero-normal check.
    """
    n = np.cross(b - a, c - a)
    norm = np.linalg.norm(n)
    if norm < _CROSS_TOL_M2:
        return np.array([0.0, 0.0, 0.0])
    return n / norm


def _write_ascii_stl(
    triangles: list[tuple[np.ndarray, np.ndarray, np.ndarray]],
    name: str,
    out_path: Path,
) -> None:
    """Write an ASCII STL file. Normals computed from vertex order."""
    lines = [f"solid {name}"]
    for a, b, c in triangles:
        n = _unit_normal(a, b, c)
        lines.append(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}")
        lines.append("    outer loop")
        for v in (a, b, c):
            lines.append(f"      vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append(f"endsolid {name}")
    out_path.write_text("\n".join(lines) + "\n")


def build_cone_column_stl_implicit(
    R_c_m: float,
    R_t_m: float,
    cone_half_angle_deg: float,
    H_dom_m: float,
    dx_sample_m: float,
    out_path: Path,
    top_extend_m: float = 0.0,
) -> Path:
    """Closed-bottom cone + column STL for gas-point-source decks (Case C26).

    Implicit-SDF + marching-cubes builder with **no inlet stub**.  The
    cone narrows from R_c down to a throat of radius R_t at y = 0, where a
    flat cap closes the vessel.  Gas enters through an MFiX point source
    (``ps_*`` keywords) inside the vessel, not through a boundary, so there is
    no opening to cut a mass inflow through.  See notes/c26_conry2026_case.md.

    All inputs SI:

    R_c_m               : column (cylindrical section) inside radius [m]
    R_t_m               : cone throat radius at the closed bottom (y = 0) [m]
    cone_half_angle_deg : cone half-angle from the vertical axis [deg]
    H_dom_m             : vessel top / pressure-outflow plane [m]
    dx_sample_m         : SDF sampling step [m]
    out_path            : destination ASCII .stl
    top_extend_m        : push the top cap this far above y = H_dom so the PO
                          plane cuts side-wall facets (spouted-bed recipe
                          Rule 19).

    Primitives (axisymmetric about the y-axis, negative inside):
      - cone   : r <= R_t + y tan(theta), y in [0, h_cone + seam]
      - column : r <= R_c,                y in [h_cone, H_dom + top_extend]
    with h_cone = (R_c - R_t) / tan(theta).  The cone's TOP cap overlaps the
    column by ``seam = dx_sample`` (the Day-10 R5 fix): with a shared plane the
    union SDF is exactly zero across the disc whenever a sampling plane lands
    on it, and marching cubes emits a spurious internal membrane.  The cone's
    BOTTOM cap at y = 0 is a real wall and is kept.

    Normals point INWARD (MFiX OUT_STL_VALUE = 1.0 internal-flow convention),
    chosen by a majority-vote probe of points offset along the facet normals.
    """
    out_path = Path(out_path)
    tan_h = math.tan(math.radians(cone_half_angle_deg))
    if not (0.0 < cone_half_angle_deg < 90.0):
        raise ValueError("cone_half_angle_deg must be in (0, 90) deg")
    if R_t_m <= 0.0:
        raise ValueError(f"R_t_m ({R_t_m}) must be > 0")
    if R_t_m >= R_c_m:
        raise ValueError(f"R_t_m ({R_t_m}) must be < R_c_m ({R_c_m})")
    h_cone_m = (R_c_m - R_t_m) / tan_h
    if h_cone_m >= H_dom_m:
        raise ValueError(
            f"cone top ({h_cone_m:.4g} m) must lie below H_dom ({H_dom_m} m)"
        )
    if dx_sample_m <= 0.0:
        raise ValueError("dx_sample_m must be positive")
    if dx_sample_m >= R_t_m:
        raise ValueError(
            f"dx_sample_m ({dx_sample_m}) must be < R_t_m ({R_t_m}) or the "
            "throat is not resolved by the sampling grid"
        )
    if top_extend_m < 0.0:
        raise ValueError("top_extend_m must be >= 0")

    import pyvista as pv

    seam_m = dx_sample_m
    y_top_m = H_dom_m + top_extend_m

    def sdf_fn(rr: np.ndarray, yy: np.ndarray) -> np.ndarray:
        r_cone = np.minimum(R_t_m + yy * tan_h, R_c_m)
        s_cone = np.maximum.reduce(
            [rr - r_cone, 0.0 - yy, yy - (h_cone_m + seam_m)]
        )
        s_col = np.maximum.reduce([rr - R_c_m, h_cone_m - yy, yy - y_top_m])
        return np.minimum(s_cone, s_col)

    margin = 2.0 * dx_sample_m
    x0, x1 = -R_c_m - margin, R_c_m + margin
    y0, y1 = -margin, y_top_m + margin
    nx = int(math.ceil((x1 - x0) / dx_sample_m)) + 1
    ny = int(math.ceil((y1 - y0) / dx_sample_m)) + 1
    xs = x0 + dx_sample_m * np.arange(nx)
    ys = y0 + dx_sample_m * np.arange(ny)
    zs = xs.copy()
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    sdf = sdf_fn(np.sqrt(X * X + Z * Z), Y).astype(np.float32)

    grid = pv.ImageData(
        dimensions=(nx, ny, nx),
        spacing=(dx_sample_m, dx_sample_m, dx_sample_m),
        origin=(x0, y0, x0),
    )
    grid.point_data["sdf"] = sdf.flatten(order="F")
    surface = grid.contour(isosurfaces=[0.0], scalars="sdf").triangulate()
    faces = surface.regular_faces
    pts = np.asarray(surface.points)
    if faces is None or len(faces) == 0:
        raise RuntimeError("marching cubes produced no triangles; check SDF")

    # Drop degenerate slivers (see _CROSS_TOL_M2).
    e1 = pts[faces[:, 1]] - pts[faces[:, 0]]
    e2 = pts[faces[:, 2]] - pts[faces[:, 0]]
    tri_n = np.cross(e1, e2)
    norms = np.linalg.norm(tri_n, axis=1)
    keep = norms >= _CROSS_TOL_M2
    faces, tri_n, norms = faces[keep], tri_n[keep], norms[keep]
    if faces.shape[0] == 0:
        raise RuntimeError("all marching-cubes faces were degenerate")

    # Majority vote: flip winding unless most normals already point INTO the
    # fluid (probe at centroid + eps * n lands where sdf < 0).
    centroids = (pts[faces[:, 0]] + pts[faces[:, 1]] + pts[faces[:, 2]]) / 3.0
    probe = centroids + 0.25 * dx_sample_m * (tri_n / norms[:, None])
    inside_frac = float(
        np.mean(sdf_fn(np.hypot(probe[:, 0], probe[:, 2]), probe[:, 1]) < 0.0)
    )
    flip = inside_frac < 0.5

    triangles: list[tuple[np.ndarray, np.ndarray, np.ndarray]] = []
    for f in faces:
        a, b, c = pts[f[0]], pts[f[1]], pts[f[2]]
        triangles.append((a, c, b) if flip else (a, b, c))
    _write_ascii_stl(triangles, "cone_column_C26_implicit", out_path)
    return out_path
