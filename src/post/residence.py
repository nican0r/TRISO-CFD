"""Particle-level residence-time histograms for CFD-DEM runs.

Day-11-12 deliverable: for every DEM/CGP parcel, measure how much time it
spends inside two user-defined regions (spout and fountain) over the
analysis window.  Histogram the per-parcel residence times; the spread of
the histogram quantifies the uniformity of parcel exposure to the spout
and fountain regions, which is a proxy for coating-thickness uniformity
(PLAN.md section 1.1 "how much time does a particle spend in the regions
where deposition mainly happens").

Reads MFiX particle VTK output (``.pvd`` + ``.vtp`` with ``vtk_data='P'``
and ``vtk_part_id=.True.``).  Only PyVista is required; no MFiX
dependency.

SI units everywhere (CLAUDE.md rule 3).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np

from src.post.read_vtk import read_pvd


RegionFn = Callable[[np.ndarray], np.ndarray]
"""Vectorized region predicate.

Takes positions as an ``(n, 3)`` array of ``[x, y, z]`` coordinates in
metres and returns a boolean mask of shape ``(n,)`` with ``True`` for
points inside the region.
"""


@dataclass(frozen=True)
class ResidenceResult:
    """Residence-time result for one named region.

    region        : region label used in plots / tables.
    t_window_s    : (t_start, t_end) analysis window used [s].
    frame_dt_s    : average frame spacing [s] (used to convert hit counts
                    to residence time).
    particle_ids  : (n_particles,) int array of unique particle ids seen
                    at least once in the window.
    hits_frames   : (n_particles,) int array; number of frames each id
                    spent inside the region.
    residence_s   : (n_particles,) float array = hits_frames * frame_dt_s.
    """

    region: str
    t_window_s: tuple[float, float]
    frame_dt_s: float
    particle_ids: np.ndarray
    hits_frames: np.ndarray
    residence_s: np.ndarray

    def summary(self) -> dict:
        """Return a small dict suitable for inclusion in a run manifest."""
        r = self.residence_s
        return {
            "region": self.region,
            "t_window_s": list(self.t_window_s),
            "frame_dt_s": float(self.frame_dt_s),
            "n_particles": int(r.size),
            "residence_mean_s": float(r.mean()) if r.size else 0.0,
            "residence_std_s": float(r.std()) if r.size else 0.0,
            "residence_min_s": float(r.min()) if r.size else 0.0,
            "residence_max_s": float(r.max()) if r.size else 0.0,
            "residence_p5_s": float(np.percentile(r, 5)) if r.size else 0.0,
            "residence_p95_s": float(np.percentile(r, 95)) if r.size else 0.0,
        }


def _read_particle_frame(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Return (positions [n,3], particle_ids [n]) from one Particles .vtp.

    Uses PyVista for both unstructured grids and polydata; MFiX writes
    particle output as .vtp (PolyData).  Particle id lives under
    ``Particle_ID`` or ``ID`` (MFiX 26.1.2 uses ``Particle_ID``).
    """
    import pyvista as pv

    mesh = pv.read(str(path))
    pts = np.asarray(mesh.points)
    # Try common field names (MFiX 26.1.2 uses Particle_ID; older uses ID).
    for key in ("Particle_ID", "ParticleID", "ID", "particle_id"):
        if key in mesh.point_data:
            ids = np.asarray(mesh.point_data[key]).astype(np.int64)
            return pts, ids
    # Fall back to point index (useful for synthetic test data without an
    # explicit id field, but will be wrong across frames if particles are
    # reordered).
    return pts, np.arange(pts.shape[0], dtype=np.int64)


def compute_residence_time(
    frames: list[tuple[float, Path]] | list[tuple[float, np.ndarray, np.ndarray]],
    region_fn: RegionFn,
    region_name: str,
    t_start_s: float = 0.0,
    t_end_s: float | None = None,
) -> ResidenceResult:
    """Compute per-particle residence time in a region.

    ``frames`` may be either:
      - a list of ``(time_s, vtp_path)`` tuples (as returned by
        ``src.post.read_vtk.read_pvd``), in which case each file is read
        on demand, or
      - a list of ``(time_s, positions, ids)`` tuples with positions as
        an ``(n, 3)`` array and ids as an int array (used by tests to
        inject synthetic trajectories without touching disk).

    For every frame in the analysis window, count how many frames each
    particle id is inside the region.  Multiply by the mean frame spacing
    to get residence time in seconds.

    Note: this is a first-order estimator -- parcels may enter/leave the
    region between frames and we only sample at frame rate.  The frame
    rate (vtk_dt_s) in Day-10/11 is 0.05 s, which is coarse but
    sufficient to resolve the spout-fountain cycle (seconds-scale).

    region_fn    : vectorized predicate ``pos (n,3) -> bool mask (n,)``.
                   See ``spout_region_fn`` and ``fountain_region_fn``
                   helpers below.
    region_name  : label for the result record.
    t_start_s    : skip frames at t < t_start_s (startup window).
    t_end_s      : skip frames at t > t_end_s (default: no upper cut).
    """
    hits: dict[int, int] = {}
    kept_times: list[float] = []
    for entry in frames:
        if len(entry) == 2:
            t, path = entry
            pts, ids = _read_particle_frame(Path(path))
        elif len(entry) == 3:
            t, pts, ids = entry
            pts = np.asarray(pts)
            ids = np.asarray(ids, dtype=np.int64)
        else:
            raise ValueError(f"frame entry must be 2- or 3-tuple, got {entry!r}")
        if t < t_start_s:
            continue
        if t_end_s is not None and t > t_end_s:
            continue
        kept_times.append(float(t))
        if pts.size == 0:
            continue
        mask = region_fn(pts).astype(bool)
        if not mask.any():
            continue
        hit_ids = ids[mask]
        # Count unique ids in this frame (a particle only contributes 1
        # per frame even if duplicated for any reason).
        for pid in np.unique(hit_ids):
            hits[int(pid)] = hits.get(int(pid), 0) + 1

    if len(kept_times) < 2:
        raise ValueError(
            "need at least 2 frames in the analysis window to measure "
            f"residence time (got {len(kept_times)})"
        )
    kept_times.sort()
    frame_dt_s = (kept_times[-1] - kept_times[0]) / max(1, len(kept_times) - 1)
    if not hits:
        return ResidenceResult(
            region=region_name,
            t_window_s=(kept_times[0], kept_times[-1]),
            frame_dt_s=frame_dt_s,
            particle_ids=np.array([], dtype=np.int64),
            hits_frames=np.array([], dtype=np.int64),
            residence_s=np.array([], dtype=float),
        )
    pids = np.array(sorted(hits.keys()), dtype=np.int64)
    counts = np.array([hits[int(p)] for p in pids], dtype=np.int64)
    return ResidenceResult(
        region=region_name,
        t_window_s=(kept_times[0], kept_times[-1]),
        frame_dt_s=frame_dt_s,
        particle_ids=pids,
        hits_frames=counts,
        residence_s=counts * frame_dt_s,
    )


# ---------- Spout / fountain region predicates for Case V ----------

def spout_region_fn(R_i_m: float, cone_top_y_m: float,
                    H_static_m: float) -> RegionFn:
    """Return a vectorized predicate for the spout column.

    Spout = central cylinder r = sqrt(x^2 + z^2) <= R_i, with y in
    [0, H_static_m].  R_i is the orifice radius (= half the orifice
    diameter D_i); H_static is the static bed height.  Points inside
    the cone frustum but outside the central column fall in the
    annulus, which we do not histogram here.

    R_i_m        : spout column radius [m].  Case V: 2.0 mm.
    cone_top_y_m : y coordinate where the cone meets the cylinder [m];
                   unused in this predicate but kept for API symmetry
                   with ``fountain_region_fn``.
    H_static_m   : static bed height [m] (upper y bound of the spout).
    """
    del cone_top_y_m

    def predicate(pos: np.ndarray) -> np.ndarray:
        r = np.sqrt(pos[:, 0] ** 2 + pos[:, 2] ** 2)
        y = pos[:, 1]
        return (r <= R_i_m) & (y >= 0.0) & (y <= H_static_m)

    return predicate


def fountain_region_fn(R_c_m: float, H_static_m: float,
                       H_dom_m: float) -> RegionFn:
    """Return a vectorized predicate for the fountain region.

    Fountain = annular/axial region above the static bed, r <= R_c and
    y in [H_static_m, H_dom_m].  This captures parcels that have been
    ejected from the spout past the bed surface; the fountain-dense
    region is near the axis, but the predicate conservatively covers
    the full column radius so radial fountain spread is included.

    R_c_m        : column (vessel) inside radius [m].  Case V: 25 mm.
    H_static_m   : static bed height [m] (lower y bound).
    H_dom_m      : computational-domain top [m] (upper y bound).
    """

    def predicate(pos: np.ndarray) -> np.ndarray:
        r = np.sqrt(pos[:, 0] ** 2 + pos[:, 2] ** 2)
        y = pos[:, 1]
        return (r <= R_c_m) & (y > H_static_m) & (y <= H_dom_m)

    return predicate


def residence_results_from_pvd(
    pvd_path: str | Path,
    regions: Mapping[str, RegionFn],
    t_start_s: float = 0.0,
    t_end_s: float | None = None,
) -> dict[str, ResidenceResult]:
    """Load a Particles .pvd and compute residence results for each region.

    Returns ``{region_name: ResidenceResult}``.
    """
    pvd_frames = read_pvd(pvd_path)
    return {
        name: compute_residence_time(
            pvd_frames, fn, region_name=name,
            t_start_s=t_start_s, t_end_s=t_end_s,
        )
        for name, fn in regions.items()
    }


def plot_residence_histogram(
    results: Mapping[str, ResidenceResult],
    out_path: str | Path,
    bins: int = 30,
    title: str | None = None,
) -> None:
    """Plot residence-time histograms, one subplot per region.

    Caption records the averaging window (t_start, t_end) per
    CLAUDE.md rule 6.
    """
    import matplotlib.pyplot as plt

    out_path = Path(out_path)
    n = len(results)
    if n == 0:
        raise ValueError("no regions to plot")
    fig, axes = plt.subplots(1, n, figsize=(5.5 * n, 4.2), sharey=False)
    if n == 1:
        axes = [axes]
    for ax, (name, res) in zip(axes, results.items()):
        if res.residence_s.size == 0:
            ax.text(0.5, 0.5, "no parcels entered region",
                    ha="center", va="center", transform=ax.transAxes)
            ax.set_title(name)
            continue
        ax.hist(res.residence_s, bins=bins, color="C0", edgecolor="k",
                alpha=0.75)
        mean = float(res.residence_s.mean())
        std = float(res.residence_s.std())
        ax.axvline(mean, color="C3", lw=1.2, ls="--",
                   label=f"mean = {mean:.2f} s")
        ax.set_xlabel(f"residence time in {name} [s]")
        ax.set_ylabel("parcel count")
        ax.set_title(
            f"{name}: N = {res.residence_s.size}, "
            f"mean = {mean:.2f} s, std = {std:.2f} s\n"
            f"window t in [{res.t_window_s[0]:.2f}, {res.t_window_s[1]:.2f}] s, "
            f"frame dt = {res.frame_dt_s*1000:.1f} ms",
            fontsize=9,
        )
        ax.legend(loc="best", fontsize=9)
        ax.grid(True, alpha=0.3)
    if title:
        fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
