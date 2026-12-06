"""Parameter builder for Case C26 (Conry et al. 2026 ORNL benchtop rig) and the
PIV rig (the user's replica of it: same layout, measured values; RIGS below).

Case C26 reproduces the MFiX CFD-CGDEM model of

    Conry, Dal Forno Chuahy, Oyedeji, Finney, Heldt, Lopez-Honorato (2026),
    Nucl. Eng. Des. 456: 115009 ("C26"),

on MFiX 23.2, C26's own release and the project default since 2026-10-24
(26.1.2 before; see MFIX_VERSIONS).  It is a separate case from Case V (different
rig, gas, particles, inlet and validation data); see
notes/c26_conry2026_case.md for the design and for every deliberate
deviation from .claude/skills/mfix-spouted-bed-recipe.

Public API:

    load_sweep(rig="C26") -> dict
    slpm_to_mass_flow(flow_slpm, rho_ref_kg_m3) -> float
    resolve_particle(case, particles) -> dict
    build_C26_3d_params(case, tstop_s=None, run_name=None, ..., rig="C26") -> dict
    write_gridmap(run_dir, gridmap) -> Path

All values SI (CLAUDE.md rule 3).  Every physical number comes from
params/*.yaml (CLAUDE.md rule 2).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Mapping, Sequence

from src.correlations import G_STD, coated_particle_stages
from src.make_case import (
    PARAMS_DIR,
    _bed_height_from_inventory,
    _load_yaml,
    _uniform_axis,
)
from src.make_stl_c26_fullface import fullface_nozzle_geometry

SLPM_TO_M3_S = 1.0e-3 / 60.0   # unit conversion only: 1 L/min in m^3/s

# Vessel STL builders (geometry.yaml spouted_bed_C26_3d ``stl_builder``).
STL_BUILDERS = ("implicit", "parametric_apex", "parametric_fullface")

# MFiX releases the template can write for (numerics.yaml
# spouted_bed_C26_3d_numerics ``mfix_version``).  23.2 (C26's release; the
# AWS image and the default for new runs since 2026-10-24) lacks four
# keywords the 26.1.2 deck sets:
# mu_g_model, ic_des_abort_on_failed_seeding, ic_des_tight_boundary_spacing
# and bc_default_walls (none in the 23.2 source; unknown keywords abort with
# Error 2000).  The template leaves them out for 23.2.
MFIX_VERSIONS = ("26.1.2", "23.2")

# DRAG_TYPE values the drag_type override accepts: the single-diameter and
# polydisperse closures that des/drag_gp_des.f evaluates for DEM/CGP parcels
# in both releases (SELECT CASE(DRAG_TYPE_ENUM); valid DRAG_TYPE strings in
# check_data/check_solids_common_all.f:251-273, 23.2).  Left out: USER_DRAG
# (needs a usr_drag.f), the SQP_* closures (superquadric particles), and
# GAO / SARKAR / RADL (particle-density closures not considered here).
DRAG_TYPES = ("TGS", "GIDASPOW", "GIDASPOW_PCF", "GIDASPOW_BLEND",
              "GIDASPOW_BLEND_PCF", "WEN_YU", "WEN_YU_PCF", "KOCH_HILL",
              "KOCH_HILL_PCF", "BVK", "TPKKV", "SYAM_OBRIEN", "DIFELICE",
              "DIFELICE_GANSER")


# The rigs the builder models and the params blocks each one reads.  numerics.yaml
# spouted_bed_C26_3d_numerics is shared (the piv_rig deck keeps C26's time step
# and PIV window); a rig's ``numerics_override`` block replaces or adds keys
# for that rig only.
RIGS = {
    "C26": {
        "sweep_file": "sweep_C26.yaml",
        "bed": "bed_C26",
        "mesh": "spouted_bed_C26_3d",
        "dem": "spouted_bed_C26_3d_dem",
        "slpm_reference": "slpm_reference_C26",
        "run_prefix": "C26",
        "model_label": "Conry et al. 2026 model",
        "case_label": "C26 (Conry et al. 2026, Nucl. Eng. Des. 456:115009)",
        "notes": "notes/c26_conry2026_case.md",
        "out_dir": "C26_3d",
        "numerics_override": None,
    },
    "piv_rig": {
        "sweep_file": "sweep_piv_rig.yaml",
        "bed": "bed_piv_rig",
        "mesh": "spouted_bed_piv_rig_3d",
        "dem": "spouted_bed_piv_rig_3d_dem",
        "slpm_reference": "slpm_reference_piv_rig",
        "run_prefix": "RIG",
        "model_label": "measured PIV rig",
        "case_label": "PIV rig (C26 layout, measured values; data/piv_rig)",
        "notes": "implementation-steps/10-piv-rig-model.md",
        "out_dir": "PIV_rig_3d",
        "numerics_override": "spouted_bed_piv_rig_3d_numerics",
    },
}


def load_sweep(rig: str = "C26") -> dict:
    """Return the rig's sweep file (for C26, params/sweep_C26.yaml: flow /
    coating-stage / charge matrix)."""
    return _load_yaml(PARAMS_DIR / RIGS[rig]["sweep_file"])


def slpm_to_mass_flow(flow_slpm: float, rho_ref_kg_m3: float) -> float:
    """Mass flow [kg/s] for a standard volumetric flow [slpm].

    rho_ref_kg_m3 is the gas density at the MFC's standard reference state
    (params/gases.yaml slpm_reference_C26).
    """
    if flow_slpm <= 0.0:
        raise ValueError(f"flow_slpm must be > 0 (got {flow_slpm})")
    if rho_ref_kg_m3 <= 0.0:
        raise ValueError(f"rho_ref_kg_m3 must be > 0 (got {rho_ref_kg_m3})")
    return float(flow_slpm) * SLPM_TO_M3_S * float(rho_ref_kg_m3)


def _volume_below(
    y_m: float, R_t_m: float, tan_t: float,
    R_glass_m: float | None = None, y_glass_cone_m: float | None = None,
) -> float:
    """Vessel volume [m^3] from y = 0 to y_m in the cone: one cone from R_t, or
    with R_glass_m the recess cone, the vertical glass bore and the glass cone."""
    def frustum(r0: float, r1: float) -> float:
        return math.pi / (3.0 * tan_t) * (r1 ** 3 - r0 ** 3)

    if R_glass_m is None or y_m <= (R_glass_m - R_t_m) / tan_t:
        return frustum(R_t_m, R_t_m + y_m * tan_t)
    y_join = (R_glass_m - R_t_m) / tan_t
    v = frustum(R_t_m, R_glass_m)
    if y_m <= y_glass_cone_m:
        return v + math.pi * R_glass_m ** 2 * (y_m - y_join)
    return (v + math.pi * R_glass_m ** 2 * (y_glass_cone_m - y_join)
            + frustum(R_glass_m, R_glass_m + (y_m - y_glass_cone_m) * tan_t))


def _height_for_volume(
    v_m3: float, y_max_m: float, R_t_m: float, tan_t: float, R_glass_m: float, y_glass_cone_m: float,
) -> float:
    """Height [m] holding v_m3 in the glass bore profile (:func:`_volume_below`)."""
    if _volume_below(y_max_m, R_t_m, tan_t, R_glass_m, y_glass_cone_m) < v_m3:
        raise ValueError(f"{v_m3} m^3 does not fit below y = {y_max_m} m")
    lo, hi = 0.0, y_max_m
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _volume_below(mid, R_t_m, tan_t, R_glass_m, y_glass_cone_m) < v_m3:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _mean_cube_normal(mu: float, sigma: float) -> float:
    """E[d^3] for a normal size distribution: mu^3 + 3 mu sigma^2."""
    return mu ** 3 + 3.0 * mu * sigma ** 2


# Smallest per-rank slab in a gridmap.dat partition [cells].  A uniform
# 9-way split of the 27-cell box already gives 3-cell slabs; MFiX keeps 2
# ghost layers per side, so thinner slabs would be mostly ghost cells.
GRIDMAP_MIN_CELLS = 3


def _n_cells_xz(mesh: Mapping[str, object], axis_on_face: bool) -> int:
    """Cells across the box in x and z (geometry.yaml spouted_bed_C26_3d).

    axis_on_face False: an ODD count (24 + 2 margins + 1 = 27), so the axis
    is a cell centre.  True: the even count 24 + 2 margins = 26, so the axis
    is the edge shared by the four central cells, as in C26's 24-cell mesh.
    """
    n = int(mesh["n_cells_across_D"]) + 2 * int(mesh["n_margin_cells_xz"])
    if axis_on_face:
        if n % 2:
            raise ValueError(f"axis_on_cell_face needs an even cell count across the box, got {n}")
        return n
    return n + (1 if n % 2 == 0 else 0)


def default_gridmap(
    axis_on_face: bool | None = None, rig: str = "C26",
) -> tuple[list[int], list[int], list[int]]:
    """The 4-rank default partition (2x1x2): halves along i and k, one rank
    along j.  [12, 12] on the 24-cell box (default since 2026-10-22),
    [12, 13] on the odd 25-cell box, [11, 12] on the PIV rig's 23-cell box.
    axis_on_face defaults to geometry.yaml ``axis_on_cell_face``."""
    mesh = _load_yaml(PARAMS_DIR / "geometry.yaml")[RIGS[rig]["mesh"]]
    if axis_on_face is None:
        axis_on_face = bool(mesh["axis_on_cell_face"])
    n = _n_cells_xz(mesh, axis_on_face)
    half = [n // 2, n - n // 2]
    return list(half), [], list(half)


def write_gridmap(run_dir: Path, gridmap: Mapping[str, Sequence[int]]) -> Path:
    """Write MFiX's gridmap.dat (dmp_modules/gridmap_mod.f, PARTITION).

    Format, read list-directed on PE_IO: ``NODESI NODESJ NODESK``, then one
    ``<rank index> <cell count>`` line per rank along i, then j, then k.
    MFiX sizes its partition arrays from the deck's nodesi/j/k, so the deck
    must carry the same rank counts (the builder sets them from the gridmap).
    """
    sizes = [list(gridmap[a]) for a in "ijk"]
    lines = [" ".join(str(len(s)) for s in sizes)]
    for s in sizes:
        lines += [f"{n} {c}" for n, c in enumerate(s)]
    path = Path(run_dir) / "gridmap.dat"
    path.write_text("\n".join(lines) + "\n")
    return path


def resolve_particle(case: Mapping[str, object], particles: Mapping[str, object]) -> dict:
    """Particle properties for one sweep row.

    The row's ``feedstock`` names a params/particles.yaml block (C26 YSZ).
    An optional ``coating_stage`` names the last TRISO layer applied to it
    (particles.yaml ``triso_coating_layers``, deposition order); every layer
    up to and including that one is added by
    :func:`src.correlations.coated_particle_stages`.  The PSD standard
    deviation of the feedstock is kept (uniform layers, assumed).

    Returns label, coating_stage (None when bare), rho_p_kg_m3, d_p_mean_m,
    d_p_sigma_m, psd_type, psd_n_sigma and the feedstock's inventory_g.
    """
    feed_key = str(case["feedstock"])
    if feed_key not in particles:
        raise KeyError(f"feedstock {feed_key!r} not in params/particles.yaml")
    feed = particles[feed_key]
    rho_p = float(feed["rho_p_kg_per_m3"])
    d_mean = float(feed["d_p_mean_m"])
    label = str(feed.get("label", feed_key))
    stage = case.get("coating_stage")
    if stage is not None:
        stage = str(stage)
        layers = particles["triso_coating_layers"]
        names = [str(layer["name"]) for layer in layers]
        if stage not in names:
            raise KeyError(f"coating_stage {stage!r} not in triso_coating_layers {names}")
        applied = layers[: names.index(stage) + 1]
        stages = coated_particle_stages(
            d_mean, rho_p,
            [(layer["name"], float(layer["t_m"]), float(layer["rho_kg_per_m3"]))
             for layer in applied],
        )
        _, d_mean, rho_p = stages[-1]
        label = f"{label} + " + " + ".join(str(layer["name"]) for layer in applied)
    return {
        "feedstock": feed_key,
        "label": label,
        "coating_stage": stage,
        "rho_p_kg_m3": rho_p,
        "d_p_mean_m": d_mean,
        "d_p_sigma_m": math.sqrt(float(feed["d_p_var_m2"])),
        "psd_type": str(feed["psd_type"]),
        "psd_n_sigma": float(feed["psd_n_sigma"]),
        "inventory_g": float(feed["inventory_g"]),
    }


def _gas_props(T_K: float, p_Pa: float, composition: Mapping[str, float]):
    from src.gasprops import gas_props

    return gas_props(T_K, p_Pa, composition)


def build_C26_3d_params(
    case: Mapping[str, object],
    tstop_s: float | None = None,
    run_name: str | None = None,
    description: str = "",
    stl_filename: str = "geometry_0001.stl",
    nodes: tuple[int, int, int] = (1, 1, 1),
    gridmap: tuple[Sequence[int], Sequence[int], Sequence[int]] | None = None,
    dx_sample_fraction: float | None = None,
    ps_momentum: bool | None = None,
    ps_point: bool | None = None,
    epg_clip: float | None = None,
    interp_scheme: str | None = None,
    drag_type: str | None = None,
    axis_on_face: bool | None = None,
    vtk_dt_background_s: float | None = None,
    stl_builder: str | None = None,
    mfix_version: str | None = None,
    rig: str = "C26",
) -> dict:
    """Assemble the template params for one row of params/sweep_C26.yaml (or
    the sweep file of ``rig``).

    case     : one entry of sweep_C26.yaml ``cases`` -- keys ``id``,
               ``feedstock`` (particles.yaml block), ``flow_slpm``,
               ``inventory_g`` (bed charge [g]; default the feedstock's),
               optional ``coating_stage`` (last TRISO layer on the
               feedstock, see :func:`resolve_particle`) and optional
               ``stat_wt`` (CGP statistical weight W; default and lower
               bound sweep ``base.stat_wt`` = 10).  Optional ``gas_case``
               (gases.yaml case; default sweep ``base.gas_case``) and
               ``slpm_reference`` (gases.yaml block; default the rig's) set
               the row's gas and its flow reference.  Optional ``dem_case``
               (geometry.yaml DEM closure block; default the rig's) sets the
               row's contact and drag closures.  The particle-wall friction
               factor is that block's ``mew_w``.
    tstop_s  : simulated end time [s]; default sweep ``base.tstop_s``.
    vtk_dt_background_s : cell-field VTK interval [s]; default
               numerics.yaml ``vtk_dt_background_s`` (0.05 s).  Short smokes
               that must resolve the ~12 Hz bed heave use 0.005 s.
    run_name : MFiX run_name; default ``C26_<id>``.
    nodes    : DMP decomposition (NI, NJ, NK); each must divide its axis.
    gridmap  : optional non-uniform DMP partition, as cell counts per rank
               along i, j and k (e.g. ([9,3,3,3,9], [104], [9,3,3,3,9])).
               Overrides ``nodes`` (which must then match its lengths or be
               left at the default). Written to gridmap.dat by
               :func:`write_gridmap`.
    dx_sample_fraction : STL SDF sampling step as a fraction of dx; default
               geometry.yaml ``dx_sample_fraction``.  Changes only the STL
               facet density (and so the cut-cell intersections), never the
               fluid mesh.
    ps_momentum : True gives the point source ps_v_g = U_nozzle (momentum
               flux m_dot * U_nozzle); False gives ps_v_g = 0, a mass-only
               source.  Default geometry.yaml ``ps_momentum``.
    ps_point : True writes the point source as a point on the axis (C26
               p.4, "a point source centered with the reactor"), which MFiX
               maps to the single -x / -z cell of the source row; False the
               2 x 2 axis cells (or the axis cell).  Axis-on-face only.
               Default geometry.yaml ``ps_point``.
    epg_clip :DES_EPG_CLIP override (gas-fraction floor, 0-1); default
               geometry.yaml ``des_epg_clip``.  Omitting the keyword (MFiX's
               default, no floor) is not offered: on this mesh it fails with
               Error 1100 in sliver cut cells under both LINEAR_HAT and
               SQUARE_DPVM (run_log 2026-10-19, c01_smoke_r5_*).
    interp_scheme : DES_INTERP_SCHEME override ('LINEAR_HAT', 'SQUARE_DPVM'
               or 'NONE'); default geometry.yaml ``des_interp_scheme``.
               SQUARE_DPVM also writes DES_INTERP_WIDTH =
               ``des_interp_width_cells`` * dx.  NONE is MFiX's default (cell
               -centred, no filter); it requires des_interp_on and
               des_interp_mean_fields false (check_solids_common_discrete.f
               "Cannot use interpolation when no scheme is selected"), which
               the deck then writes.
    drag_type : DRAG_TYPE override, one of DRAG_TYPES; default
               geometry.yaml ``drag_type`` (TGS, C26 2.2.1).  For closure
               sensitivity screens only (notes/c26_conry2026_case.md, "drag
               closure test"); C26 Table 1 / 2.2.1 is TGS.
    axis_on_face : grid layout; default geometry.yaml ``axis_on_cell_face``.
               False: odd cell count, axis at a cell centre, one-cell point
               source.  True: C26's layout, even count with the axis on the
               edge of the four central cells, point source over those 2 x 2
               cells.
    mfix_version : MFiX release the deck is for, one of MFIX_VERSIONS;
               default numerics.yaml ``mfix_version`` (23.2).  '23.2' leaves out
               the four 26.1.2-only keywords.  Three map exactly onto 23.2's
               fixed behaviour; the lattice keeps a one-radius margin in
               the IC box (= ic_des_tight_boundary_spacing .False.).
    rig      : one of RIGS; picks the params blocks (default 'C26').  Every
               other argument works the same for both.

    Geometry (bed_C26, spouted_bed_C26_3d):
      - vessel: cone from a closed throat (r = R_t, y = 0) to the column
        (r = R_c), column up to the pressure outlet at y = H_dom;
      - uniform mesh dx = D_c / n_cells_across_D (2.1 mm); by default an ODD
        number of cells across the box so the vessel axis is a cell centre;
      - gas enters through a point source centred on the axis in the first
        fluid row above the cap (C26 2.2.1): the axis cell, or the 2 x 2
        cells around the axis with ``axis_on_face``.  ps_v_g is 0 for the
        default mass-only source, or the nozzle exit velocity (momentum flux
        m_dot * U_nozzle) with ``ps_momentum``.
      - stl_builder 'implicit' (default, geometry.yaml ``stl_builder``): the
        marching-cubes STL with a flat cap at y = 0 and the point source
        ``ps_row_offset_cells`` rows above it.  'parametric_apex':
        src/make_stl_c26_apex.py continues the cone to its apex at
        y = -R_t / tan(theta); the point source moves to the tip row
        ``ps_tip_row_offset_cells`` (y in [-dx, 0]), whose open top face is
        pi R_t^2.  Nothing else in the deck changes.
        'parametric_fullface': src/make_stl_c26_fullface.py; the apex cone
        with a square bore one cell wide cut into its tip, around the axis
        cell of the ODD layout
        (forced; ``axis_on_face`` True is an error), the source is that cell
        in the row ``ps_tip_row_offset_cells``, open only through its whole
        top face dx^2, and ps_v_g = Q / dx^2 with ``ps_momentum`` (the C26
        authors' "velocity mag ... based on the local mesh", 2026-10-27).
    """
    geometry = _load_yaml(PARAMS_DIR / "geometry.yaml")
    particles = _load_yaml(PARAMS_DIR / "particles.yaml")
    gases = _load_yaml(PARAMS_DIR / "gases.yaml")
    numerics_file = _load_yaml(PARAMS_DIR / "numerics.yaml")
    if rig not in RIGS:
        raise ValueError(f"rig must be one of {tuple(RIGS)}, got {rig!r}")
    blocks = RIGS[rig]
    numerics = dict(numerics_file["spouted_bed_C26_3d_numerics"])
    if blocks["numerics_override"] is not None:
        numerics.update(numerics_file[blocks["numerics_override"]])
    sweep = load_sweep(rig)

    bed = geometry[blocks["bed"]]
    mesh = geometry[blocks["mesh"]]
    dem_case = str(case.get("dem_case", blocks["dem"]))
    if dem_case not in geometry:
        raise KeyError(f"dem_case {dem_case!r} is not a params/geometry.yaml block")
    dem = geometry[dem_case]
    scheme = str(interp_scheme or dem["des_interp_scheme"])
    if epg_clip is not None and not 0.0 < float(epg_clip) < 1.0:
        raise ValueError(f"epg_clip must be in (0, 1), got {epg_clip}")
    if scheme not in ("LINEAR_HAT", "SQUARE_DPVM", "NONE"):
        raise ValueError(f"interp_scheme must be LINEAR_HAT, SQUARE_DPVM or NONE, got {scheme!r}")
    drag = str(drag_type or dem["drag_type"])
    if drag not in DRAG_TYPES:
        raise ValueError(f"drag_type must be one of {DRAG_TYPES}, got {drag!r}")
    mfix_version = str(numerics["mfix_version"] if mfix_version is None else mfix_version)
    if mfix_version not in MFIX_VERSIONS:
        raise ValueError(f"mfix_version must be one of {MFIX_VERSIONS}, got {mfix_version!r}")
    base = sweep["base"]

    case_id = str(case["id"])
    particle = resolve_particle(case, particles)
    feed_key = particle["feedstock"]
    flow_slpm = float(case["flow_slpm"])
    # base.stat_wt is both the default W and its lower bound: larger
    # particles get larger parcels, never a smaller W.
    stat_wt_min = float(base["stat_wt"])
    stat_wt = float(case.get("stat_wt", stat_wt_min))
    mew_w = float(dem["mew_w"])
    if stat_wt < stat_wt_min:
        raise ValueError(
            f"stat_wt must be >= {stat_wt_min:g} (got {stat_wt}); larger particles "
            "use larger parcels, not a smaller W")
    if not (0.0 <= mew_w <= 1.0):
        raise ValueError(f"mew_w must be in [0, 1] (got {mew_w})")
    mew_rw = None if dem.get("mew_rw") is None else float(dem["mew_rw"])
    if mew_rw is not None and mew_rw < 0.0:
        raise ValueError(f"mew_rw must be >= 0 (got {mew_rw})")
    tstop_s = float(base["tstop_s"] if tstop_s is None else tstop_s)
    if tstop_s <= 0.0:
        raise ValueError(f"tstop_s must be > 0 (got {tstop_s})")
    run_name = run_name or f"{blocks['run_prefix']}_{case_id}"

    # ---- geometry --------------------------------------------------------
    D_c_m = float(bed["D_c_m"])
    R_c_m = 0.5 * D_c_m
    R_n_m = 0.5 * float(bed["D_nozzle_m"])
    R_t_m = 0.5 * float(bed["D_throat_m"])
    cone_half_angle_deg = 0.5 * float(bed["cone_angle_deg"])
    tan_t = math.tan(math.radians(cone_half_angle_deg))
    # Rim pocket (PIV rig): the cone runs on past the column to R_rim, a vertical
    # wall up to y_rim_top, then the column (STL docstring,
    # src/make_stl_c26_fullface.py).
    R_rim_m = 0.5 * float(bed["D_rim_m"]) if "D_rim_m" in bed else None
    y_rim_top_m = float(bed["y_rim_top_m"]) if "y_rim_top_m" in bed else None
    R_cone_top_m = R_c_m if R_rim_m is None else R_rim_m
    # Glass bore (PIV rig): the recess line stops at the glass radius, a vertical
    # wall runs up to the plug top + F12, and the glass cone starts there.
    R_glass_m = y_glass_join_m = y_glass_cone_m = None
    if "D_glass_bore_m" in bed:
        R_glass_m = 0.5 * float(bed["D_glass_bore_m"])
        y_glass_join_m = (R_glass_m - R_t_m) / tan_t
        y_plug_top_m = (0.5 * float(bed["D_recess_top_m"]) - R_t_m) / tan_t
        y_glass_cone_m = y_plug_top_m + float(bed["L_straight_bore_m"])
        h_cone_m = y_glass_cone_m + (R_cone_top_m - R_glass_m) / tan_t
    else:
        h_cone_m = (R_cone_top_m - R_t_m) / tan_t

    n_across = int(mesh["n_cells_across_D"])
    n_vert = int(mesh["n_cells_vertical"])
    n_margin_xz = int(mesh["n_margin_cells_xz"])
    n_below = int(mesh["n_margin_cells_below"])
    if n_across < 2 or n_vert < 2 or n_margin_xz < 0 or n_below < 1:
        raise ValueError("invalid spouted_bed_C26_3d cell counts")
    dx_m = D_c_m / n_across
    H_dom_m = n_vert * dx_m
    if h_cone_m >= H_dom_m:
        raise ValueError(f"cone height {h_cone_m} m exceeds H_dom {H_dom_m} m")

    stl_builder = str(mesh["stl_builder"] if stl_builder is None else stl_builder)
    if stl_builder not in STL_BUILDERS:
        raise ValueError(f"stl_builder must be one of {STL_BUILDERS}, got {stl_builder!r}")
    fullface = stl_builder == "parametric_fullface"
    if R_rim_m is not None and not fullface:
        raise ValueError("the rim pocket is built by stl_builder parametric_fullface only")
    # Odd count -> axis at a cell centre; even (axis_on_face) -> axis on the
    # edge shared by the four central cells.  The full-face nozzle is the
    # axis cell, so it needs the odd layout.
    if fullface:
        if axis_on_face:
            raise ValueError("parametric_fullface needs the odd layout (axis at a cell "
                             "centre); do not combine it with axis_on_face")
        axis_on_face = False
    axis_on_face = bool(mesh["axis_on_cell_face"] if axis_on_face is None else axis_on_face)
    n_xz = _n_cells_xz(mesh, axis_on_face)
    x_half_m = 0.5 * n_xz * dx_m
    if R_cone_top_m > x_half_m:
        raise ValueError(f"the vessel (r = {R_cone_top_m} m) does not fit the box "
                         f"(half-width {x_half_m} m)")
    dx_m_list = _uniform_axis(dx_m, 2.0 * x_half_m)
    dz_m_list = _uniform_axis(dx_m, 2.0 * x_half_m)
    y_min_m = -n_below * dx_m
    dy_m_list = _uniform_axis(dx_m, H_dom_m - y_min_m)
    imax, jmax, kmax = len(dx_m_list), len(dy_m_list), len(dz_m_list)
    if imax != n_xz or kmax != n_xz or jmax != n_vert + n_below:
        raise AssertionError("mesh construction mismatch")

    if gridmap is not None:
        if len(gridmap) != 3:
            raise ValueError("gridmap needs cell counts for i, j and k")
        # An empty axis means one rank spanning it.
        gridmap = tuple([int(n) for n in sizes] if sizes else [n_cells]
                        for sizes, n_cells in zip(gridmap, (imax, jmax, kmax)))
        lengths = tuple(len(sizes) for sizes in gridmap)
        if tuple(nodes) not in ((1, 1, 1), lengths):
            raise ValueError(f"nodes={tuple(nodes)} conflicts with gridmap ranks {lengths}")
        for axis, sizes, n_cells in zip("ijk", gridmap, (imax, jmax, kmax)):
            if sum(sizes) != n_cells:
                raise ValueError(
                    f"gridmap {axis} sizes {sizes} sum to {sum(sizes)}, not {n_cells}")
            if min(sizes) < GRIDMAP_MIN_CELLS:
                raise ValueError(
                    f"gridmap {axis} sizes {sizes}: each rank needs >= "
                    f"{GRIDMAP_MIN_CELLS} cells")
        nodes = lengths
    ni, nj, nk = (int(nodes[0]), int(nodes[1]), int(nodes[2]))
    if min(ni, nj, nk) < 1:
        raise ValueError(f"nodes must be positive integers; got {nodes}")
    if gridmap is None and (imax % ni or jmax % nj or kmax % nk):
        raise ValueError(
            f"nodes=({ni},{nj},{nk}) does not divide mesh "
            f"(imax={imax}, jmax={jmax}, kmax={kmax})"
        )

    # Point-source cells, centred on the axis: the axis cell, or the 2 x 2
    # cells that share the axis edge.  With ps_point the deck writes a point
    # on the axis instead, which MFiX maps to ONE cell (get_ps.f: I_W = I_E =
    # CALC_CELL(x); CALC_CELL snaps to the nearest face, so a point on the
    # axis face lands in the -x / -z cell).  At a cell centre (odd layout)
    # CALC_CELL ties and returns the neighbour, hence axis-on-face only.
    ps_point = bool(mesh["ps_point"] if ps_point is None else ps_point)
    if ps_point and not axis_on_face:
        raise ValueError("ps_point needs axis_on_face: a point at a cell centre "
                         "maps to the neighbouring cell (calc_cell.f)")
    if ps_point:
        ps_cells = 1
        ps_cell_x = (-dx_m, 0.0)          # the -x / -z cell MFiX picks
    else:
        ps_cells = 2 if axis_on_face else 1
        ps_cell_x = (-0.5 * ps_cells * dx_m, 0.5 * ps_cells * dx_m)
    ps_row = int(mesh["ps_row_offset_cells"])
    if ps_row < 0:
        raise ValueError("ps_row_offset_cells must be >= 0")
    y_apex_m = None
    nozzle = None
    if stl_builder == "parametric_apex":
        # The cone's virtual apex; the source fills the grid row holding it.
        y_apex_m = -R_t_m / tan_t
        ps_row = int(mesh["ps_tip_row_offset_cells"])
        if ps_row < -n_below:
            raise ValueError("ps_tip_row_offset_cells lies below the box")
        if not (ps_row * dx_m <= y_apex_m < (ps_row + 1) * dx_m):
            raise ValueError(
                f"tip row {ps_row} (y in [{ps_row * dx_m:.4e}, {(ps_row + 1) * dx_m:.4e}] m) "
                f"does not contain the apex y = {y_apex_m:.4e} m")
    elif fullface:
        # The nozzle cell, walled on its sides and bottom; its floor sliver
        # needs a row below it inside the box.
        ps_row = int(mesh["ps_tip_row_offset_cells"])
        if ps_row - 1 < -n_below:
            raise ValueError("the full-face nozzle needs a cell row below its source row")
        nozzle = fullface_nozzle_geometry(
            R_t_m=R_t_m, cone_half_angle_deg=cone_half_angle_deg, cell_half_m=0.5 * dx_m,
            nozzle_y_s_m=ps_row * dx_m,
            wall_offset_m=float(mesh["stl_fullface_wall_offset_frac"]) * dx_m,
        )
    ps_y_s_m = ps_row * dx_m
    ps_y_n_m = (ps_row + 1) * dx_m
    ps_y_m = 0.5 * (ps_y_s_m + ps_y_n_m)
    # A point's y must lie within half a cell of the row's north face for
    # CALC_CELL to return this row; the lower half maps to the row below and
    # mid-row is a tie decided by round-off, so sit a quarter cell below.
    ps_point_y_m = ps_y_n_m - 0.25 * dx_m
    r_cone_at_ps_top = R_t_m + ps_y_n_m * tan_t

    # ---- gas and operating point ----------------------------------------
    gas_case = str(case.get("gas_case", base["gas_case"]))
    gas = gases["cases"][gas_case]
    ref = gases[str(case.get("slpm_reference", blocks["slpm_reference"]))]
    rho_g, mu_g = _gas_props(gas["T_K"], gases["pressure_Pa"], gas["composition"])
    rho_ref, _ = _gas_props(ref["T_K"], ref["p_Pa"], ref["composition"])
    m_dot = slpm_to_mass_flow(flow_slpm, rho_ref)
    Q_actual = m_dot / rho_g
    A_nozzle = math.pi * R_n_m ** 2
    U_nozzle = Q_actual / A_nozzle
    U_sup = Q_actual / (math.pi * R_c_m ** 2)
    U_ps_cell = Q_actual / (ps_cell_x[1] - ps_cell_x[0]) ** 2   # mean velocity over the PS footprint
    # Open cross-section at the top of the source row and the mean velocity
    # through it: with the apex STL it is pi R_t^2 = A_nozzle, so U_nozzle;
    # with the full-face nozzle it is the source cell's top face, dx^2.
    if fullface:
        r_cone_at_ps_top = None
        ps_open_area = nozzle["nozzle_face_area_m2"]
    else:
        ps_open_area = math.pi * r_cone_at_ps_top ** 2
    U_ps_exit = Q_actual / ps_open_area
    # Point-source velocity with momentum: the nozzle exit velocity, or for
    # the full-face nozzle the velocity through the cell face (C26 authors:
    # "Velocity mag is calculated based on the local mesh characteristics").
    ps_momentum = bool(mesh["ps_momentum"] if ps_momentum is None else ps_momentum)
    ps_v_g = (U_ps_exit if fullface else U_nozzle) if ps_momentum else 0.0

    # ---- time step: the paper's step, capped by recipe Rule 9 per case ----
    dt_max_paper_s = float(numerics["dt_max_paper_s"])
    dt_max_s = min(dt_max_paper_s, float(numerics["cfl_target"]) * dx_m / U_nozzle)
    dt_s = float(numerics["dt_init_fraction"]) * dt_max_s

    # ---- particles -------------------------------------------------------
    rho_p = particle["rho_p_kg_m3"]
    d_mean = particle["d_p_mean_m"]
    sigma = particle["d_p_sigma_m"]
    n_sig = particle["psd_n_sigma"]
    d_min = d_mean - n_sig * sigma
    d_max = d_mean + n_sig * sigma
    if d_min <= 0.0:
        raise ValueError(f"{feed_key}: mean - n_sigma*sigma <= 0")
    m_bed = float(case.get("inventory_g", particle["inventory_g"])) * 1.0e-3
    if m_bed <= 0.0:
        raise ValueError(f"inventory_g must be > 0 (got {m_bed * 1e3} g)")
    eps_s_ic = float(dem["eps_s_ic"])
    eps_s_packed = float(dem["eps_s_packed"])

    def _h(eps: float, half_deg: float) -> float:
        return _bed_height_from_inventory(
            mass_kg=m_bed, rho_p_kg_m3=rho_p, eps_s_bed=eps, R_i_m=R_t_m,
            cone_half_angle_deg=half_deg, R_c_m=R_cone_top_m,
        )

    if R_glass_m is None:
        H_ic_m = _h(eps_s_ic, cone_half_angle_deg)
        H_static_m = _h(eps_s_packed, cone_half_angle_deg)
    else:
        H_ic_m, H_static_m = (
            _height_for_volume(m_bed / (rho_p * eps), h_cone_m, R_t_m, tan_t, R_glass_m,
                               y_glass_cone_m)
            for eps in (eps_s_ic, eps_s_packed))
    if mesh.get("ic_top_on_grid_row", False):
        # MFiX snaps ic_y_n to the nearest row and counts parcels from the
        # snapped fluid volume (generate_particles_mod.f:328, GET_IC_VOLUME), so
        # keep the charge: put H_ic on the row and solve ic_ep_s for its volume.
        H_ic_m = round(H_ic_m / dx_m) * dx_m
        eps_s_ic = m_bed / (rho_p * _volume_below(H_ic_m, R_t_m, tan_t, R_glass_m, y_glass_cone_m))
    # Cross-check of the C25/C26 Fig. 1 "~25 mm" annotation (not a model input).
    H_static_if_90deg_m = _h(eps_s_packed, 45.0)
    if H_ic_m >= H_dom_m:
        raise ValueError(f"IC region top H_ic {H_ic_m} m exceeds H_dom {H_dom_m} m")
    if R_rim_m is not None and H_ic_m >= h_cone_m:
        # _h() continues as a cylinder of R_rim above the cone, not the rim band.
        raise ValueError(f"IC region top H_ic {H_ic_m} m is above the cone top {h_cone_m} m")

    n_real = m_bed / (rho_p * math.pi / 6.0 * _mean_cube_normal(d_mean, sigma))
    # CGP at any W: W = 1 (PIV rig; C26 Table 2 steel) is the same code path as
    # the coarse-grained decks, with parcel = particle (des/drag_gp_des.f:111).
    solids_model = "CGP"
    m_parcel = stat_wt * rho_p * math.pi / 6.0 * d_mean ** 3
    d_parcel = d_mean * stat_wt ** (1.0 / 3.0)   # CGP parcel diameter [m]
    dt_rayleigh_s = math.pi * math.sqrt(m_parcel / float(dem["kn"]))

    # Optional wall-only adhesion (dem block ``wall_adhesion_weights``): MFiX's
    # van der Waals wall force with asperities = 0 peaks at A_w R / (6 s_in^2)
    # (des/calc_collision_wall_mod.f), so A_w follows from the wanted peak pull.
    wall_adhesion = None
    if dem.get("wall_adhesion_weights") is not None:
        if stat_wt != 1.0:
            raise ValueError("wall adhesion is sized for real particles (stat_wt = 1), "
                             f"got stat_wt {stat_wt}")
        s_in = float(dem["wall_adhesion_plateau_gap_m"])
        s_out = float(dem["wall_adhesion_cutoff_gap_m"])
        if not 0.0 < s_in <= s_out:
            raise ValueError(f"wall adhesion gaps need 0 < plateau <= cutoff, got {s_in}, {s_out}")
        force_n = float(dem["wall_adhesion_weights"]) * m_parcel * G_STD
        wall_adhesion = {
            "force_N": force_n,
            "wall_hamaker_J": 6.0 * force_n * s_in ** 2 / (0.5 * d_mean),
            "inner_cutoff_m": s_in, "outer_cutoff_m": s_out,
        }

    # ---- output windows --------------------------------------------------
    piv_dt = float(numerics["piv_frame_dt_s"])
    piv_n = int(numerics["piv_n_frames"])
    piv_t_end = tstop_s
    piv_t_start = max(0.0, tstop_s - piv_n * piv_dt)

    stage_txt = particle["coating_stage"] or "bare"
    return {
        "rig": rig,
        "case_id": case_id,
        "feedstock": feed_key,
        "feedstock_label": particle["label"],
        "coating_stage": particle["coating_stage"],
        "description": description or (
            f"{blocks['run_prefix']} {case_id}: {feed_key} ({stage_txt}), {m_bed * 1e3:g} g, "
            f"{flow_slpm:g} slpm {gas['short']} ({blocks['model_label']})"
        ),
        "run_name": run_name,
        "mfix_version": mfix_version,
        "run_type": "new",
        "tstop_s": tstop_s,
        "dt_s": dt_s,
        "dt_max_s": dt_max_s,
        "dt_max_paper_s": dt_max_paper_s,
        "dt_min_s": float(numerics["dt_min_s"]),
        "max_nit": int(numerics["max_nit"]),
        # LEQ_IT(1); None leaves the keyword out (MFiX default, the C26 decks).
        "leq_it_pressure": (None if numerics.get("leq_it_pressure") is None
                            else int(numerics["leq_it_pressure"])),
        "nodes_i": ni, "nodes_j": nj, "nodes_k": nk, "nranks": ni * nj * nk,
        "gridmap": None if gridmap is None else {
            "i": gridmap[0], "j": gridmap[1], "k": gridmap[2]},
        # mesh
        "axis_on_cell_face": axis_on_face,
        "imax": imax, "jmax": jmax, "kmax": kmax,
        "n_cells_total": imax * jmax * kmax,
        "dx_m": dx_m,
        "dx_m_list": dx_m_list, "dy_m_list": dy_m_list, "dz_m_list": dz_m_list,
        "x_min_m": -x_half_m, "x_max_m": x_half_m,
        "z_min_m": -x_half_m, "z_max_m": x_half_m,
        "y_min_m": y_min_m, "H_dom_m": H_dom_m,
        # vessel / STL
        "stl_filename": stl_filename,
        "D_c_m": D_c_m, "R_c_m": R_c_m, "R_t_m": R_t_m, "R_nozzle_m": R_n_m,
        "cone_half_angle_deg": cone_half_angle_deg,
        "h_cone_m": h_cone_m,
        "n_cells_across_D": n_across,
        "R_rim_m": R_rim_m, "y_rim_top_m": y_rim_top_m,
        "R_glass_m": R_glass_m, "y_glass_join_m": y_glass_join_m,
        "y_glass_cone_m": y_glass_cone_m,
        "dx_sample_m": float(mesh["dx_sample_fraction"] if dx_sample_fraction is None
                             else dx_sample_fraction) * dx_m,
        "top_extend_m": float(mesh["top_extend_m"]),
        "stl_builder": stl_builder,
        "y_apex_m": y_apex_m,
        "stl_apex_sagitta_max_m": float(mesh["stl_apex_sagitta_max_m"]),
        "stl_apex_band_height_m": float(mesh["stl_apex_band_height_cells"]) * dx_m,
        "stl_fullface_wall_offset_m": (float(mesh["stl_fullface_wall_offset_frac"]) * dx_m
                                       if fullface else None),
        "nozzle_half_width_m": nozzle["half_width_m"] if fullface else None,
        "y_nozzle_floor_m": nozzle["y_floor_m"] if fullface else None,
        "y_bore_curve_min_m": nozzle["y_curve_min_m"] if fullface else None,
        "y_bore_curve_max_m": nozzle["y_curve_max_m"] if fullface else None,
        "nozzle_neighbour_fluid_fraction": (nozzle["neighbour_fluid_fraction"]
                                            if fullface else None),
        # point source
        "ps_x_m": 0.0, "ps_y_m": ps_y_m, "ps_z_m": 0.0,
        "ps_cell_x_w_m": ps_cell_x[0], "ps_cell_x_e_m": ps_cell_x[1],
        "ps_cell_y_s_m": ps_y_s_m, "ps_cell_y_n_m": ps_y_n_m,
        "ps_cell_z_b_m": ps_cell_x[0], "ps_cell_z_t_m": ps_cell_x[1],
        "ps_footprint_cells": ps_cells,   # PS cells along x and along z
        # The PS region the deck writes: the cells above, or a point on the
        # axis that MFiX maps to the one ps_cell_* cell (monitors keep the cell).
        "ps_point": ps_point,
        "ps_region_x_w_m": 0.0 if ps_point else ps_cell_x[0],
        "ps_region_x_e_m": 0.0 if ps_point else ps_cell_x[1],
        "ps_region_y_s_m": ps_point_y_m if ps_point else ps_y_s_m,
        "ps_region_y_n_m": ps_point_y_m if ps_point else ps_y_n_m,
        "ps_region_z_b_m": 0.0 if ps_point else ps_cell_x[0],
        "ps_region_z_t_m": 0.0 if ps_point else ps_cell_x[1],
        "ps_row_offset_cells": ps_row,
        "r_cone_at_ps_top_m": r_cone_at_ps_top,
        "ps_open_area_m2": ps_open_area,
        "ps_massflow_g_kg_s": m_dot,
        "ps_momentum": ps_momentum,
        "ps_v_g_m_s": ps_v_g,
        # operating point (provenance)
        "flow_slpm": flow_slpm,
        "Q_actual_m3_s": Q_actual,
        "U_nozzle_m_s": U_nozzle,
        "U_sup_m_s": U_sup,
        "U_ps_cell_m_s": U_ps_cell,
        "U_ps_exit_m_s": U_ps_exit,
        "rho_g_kg_m3": float(rho_g), "mu_g_pa_s": float(mu_g),
        "rho_ref_kg_m3": float(rho_ref),
        "gas_case": gas_case,
        "gas_short": str(gas["short"]),
        "T_g_K": float(gas["T_K"]),
        "p_g_Pa": float(gases["pressure_Pa"]),
        # solids
        "solids_model": solids_model,
        "cgp_stat_wt": stat_wt,
        "rho_p_kg_m3": rho_p,
        "d_p_m": d_mean,
        "psd_type": particle["psd_type"],
        "psd_mean_dp_m": d_mean, "psd_stdev_m": sigma,
        "psd_min_dp_m": d_min, "psd_max_dp_m": d_max,
        "inventory_kg": m_bed,
        "eps_s_ic": eps_s_ic, "ep_g_ic": 1.0 - eps_s_ic,
        "H_ic_m": H_ic_m,
        "eps_s_packed": eps_s_packed,
        "H_static_m": H_static_m,
        "H_static_if_90deg_m": H_static_if_90deg_m,
        "H_mid_m": 0.5 * H_static_m,
        "n_real_particles": n_real,
        "n_parcels_est": n_real / stat_wt,
        "d_parcel_m": d_parcel,
        "dx_over_d_parcel": dx_m / d_parcel,
        "dt_rayleigh_s": dt_rayleigh_s,
        # DEM closure (the row's dem_case block; C26 Table 1 by default)
        "dem_case": dem_case,
        "drag_type": drag,
        "kn": float(dem["kn"]), "kn_w": float(dem["kn_w"]),
        "kt_fac": float(dem["kt_fac"]), "kt_w_fac": float(dem["kt_w_fac"]),
        "mew": float(dem["mew"]), "mew_w": mew_w,
        "des_en_input_pp": float(dem["des_en_input_pp"]),
        "des_en_input_pw": float(dem["des_en_input_pw"]),
        "des_etat_fac": float(dem["des_etat_fac"]),
        "des_etat_w_fac": float(dem["des_etat_w_fac"]),
        "wall_adhesion": wall_adhesion,
        # MEW_RW; None leaves the keyword out (MFiX default 0).
        "mew_rw": mew_rw,
        "des_interp_scheme": scheme,
        "des_interp_on": scheme != "NONE",
        "des_interp_mean_fields": scheme != "NONE",
        "des_interp_width_m": (float(dem["des_interp_width_cells"]) * dx_m
                               if scheme == "SQUARE_DPVM" else None),
        "des_epg_clip": float(dem["des_epg_clip"] if epg_clip is None else epg_clip),
        # output
        "monitor_dt_s": float(numerics["monitor_dt_s"]),
        "vtk_dt_background_s": float(numerics["vtk_dt_background_s"]
                                     if vtk_dt_background_s is None else vtk_dt_background_s),
        "vtk_dt_particles_s": float(numerics["vtk_dt_particles_s"]),
        "piv_frame_dt_s": piv_dt,
        "piv_n_frames": piv_n,
        "piv_t_start_s": piv_t_start,
        "piv_t_end_s": piv_t_end,
    }
