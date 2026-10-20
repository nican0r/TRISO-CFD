"""Day-11-12 V_3d_dem post-processing: time-averaged centerline v_g vs
height overlay (vs Day-10 PIC baseline and S1 Fig. 1), plus particle
residence-time histograms in the spout and fountain regions.

Headless-safe (prefixes MPLBACKEND=Agg if unset).  Reuses the Day-10
post helpers (centerline v_g, dP, inventory, CFL) wherever possible to
keep the DEM-vs-PIC comparison fair.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src.post.plot_V_3d_day10 import (  # noqa: E402
    check_max_cfl,
    plot_centerline_vg,
    plot_dp_and_inventory,
    plot_inlet_psd,
)
from src.post.residence import (  # noqa: E402
    fountain_region_fn,
    plot_residence_histogram,
    residence_results_from_pvd,
    spout_region_fn,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RUN_DIR = REPO_ROOT / "cases" / "V_3d" / "day11"
DEFAULT_OUT_DIR = REPO_ROOT / "results"
DEFAULT_DIGITIZED = REPO_ROOT / "data" / "digitized" / "s1_fig1_centerline_vg_exp.csv"


def _load_manifest(run_dir: Path) -> dict:
    return json.loads((run_dir / "manifest.json").read_text())


def _cone_top_y_m(R_c_m: float, R_i_m: float, half_angle_deg: float) -> float:
    import math
    return (R_c_m - R_i_m) / math.tan(math.radians(half_angle_deg))


def plot_residence(run_dir: Path, out_path: Path,
                   t_startup_s: float,
                   R_i_m: float, R_c_m: float,
                   H_static_m: float, H_dom_m: float,
                   cone_half_angle_deg: float) -> dict:
    pvd_path = run_dir / "PARTICLES.pvd"
    if not pvd_path.exists():
        # MFiX may uppercase or lowercase the filebase; try alternate.
        for alt in ("Particles.pvd", "particles.pvd"):
            cand = run_dir / alt
            if cand.exists():
                pvd_path = cand
                break
    if not pvd_path.exists():
        raise FileNotFoundError(
            f"no particles .pvd under {run_dir} "
            f"(looked for PARTICLES.pvd / Particles.pvd / particles.pvd)"
        )
    cone_top_y = _cone_top_y_m(R_c_m, R_i_m, cone_half_angle_deg)
    regions = {
        "spout":    spout_region_fn(R_i_m, cone_top_y, H_static_m),
        "fountain": fountain_region_fn(R_c_m, H_static_m, H_dom_m),
    }
    results = residence_results_from_pvd(
        pvd_path, regions, t_start_s=t_startup_s,
    )
    plot_residence_histogram(
        results, out_path,
        title=f"V_3d_dem (Day 11-12): parcel residence in spout vs fountain",
    )
    rows = []
    for name, res in results.items():
        rows.append({"region": name, **res.summary()})
    pd.DataFrame(rows).to_csv(out_path.with_suffix(".csv"), index=False)
    return {name: res.summary() for name, res in results.items()}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-dir", type=Path, default=DEFAULT_RUN_DIR)
    p.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--digitized", type=Path, default=DEFAULT_DIGITIZED)
    p.add_argument("--t-startup", type=float, default=1.0,
                   help="skip the startup window [s] for time-avg and residence")
    args = p.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)
    manifest = _load_manifest(args.run_dir)
    dx_min_m = float(manifest["dx_min_m"])

    # Centerline v_g (Day-10 helper, Day-11 outputs).
    pvd = args.run_dir / "BACKGROUND.pvd"
    r_select_m = 0.002 + 1.5 * dx_min_m
    centerline_png = args.out_dir / "fig_d11_V_3d_dem_centerline_vg.png"
    if pvd.exists():
        centerline_info = plot_centerline_vg(
            pvd, centerline_png, args.digitized,
            r_select_m=r_select_m, t_startup_s=args.t_startup,
            u_in_m_s=manifest.get("U_in_m_s"),
        )
        print(f"wrote {centerline_png}  "
              f"({centerline_info['n_frames']} frames, "
              f"window {centerline_info['t_window_s']})")
    else:
        print(f"skip centerline: {pvd} not found")

    # Residence-time histogram (Day-11-12 primary deliverable).
    residence_png = args.out_dir / "fig_d11_V_3d_dem_residence.png"
    H_dom_m = float(manifest["H_dom_m"])
    H_static_m = float(manifest["H_static_m"])
    # bed_V geometry: R_c = 25 mm, R_i = 2 mm, cone half-angle 30 deg.
    # These come from params/geometry.yaml bed_V (not the manifest).
    R_i_m = 0.002
    R_c_m = 0.025
    cone_half_angle_deg = 30.0
    try:
        residence_info = plot_residence(
            args.run_dir, residence_png,
            t_startup_s=args.t_startup,
            R_i_m=R_i_m, R_c_m=R_c_m,
            H_static_m=H_static_m, H_dom_m=H_dom_m,
            cone_half_angle_deg=cone_half_angle_deg,
        )
        print(f"wrote {residence_png}")
        for name, s in residence_info.items():
            print(f"  {name}: N={s['n_particles']}, "
                  f"mean={s['residence_mean_s']:.3f} s, "
                  f"std={s['residence_std_s']:.3f} s")
    except FileNotFoundError as exc:
        print(f"skip residence: {exc}")

    # Optional supporting plots (shared with Day 10).  Each is guarded so
    # a partial run (no monitors yet) still produces the two required figs.
    psd_png = args.out_dir / "fig_d11_V_3d_dem_psd.png"
    dp_png = args.out_dir / "fig_d11_V_3d_dem_dP.png"
    inv_png = args.out_dir / "fig_d11_V_3d_dem_inventory.png"
    cfl_csv = args.out_dir / "fig_d11_V_3d_dem_cfl.csv"
    try:
        psd_info = plot_inlet_psd(
            args.run_dir, psd_png, t_startup_s=args.t_startup,
            monitor_dt_s=manifest.get("monitor_dt_s", 1e-3),
            prefix="V_3D_DEM", label="V_3d_dem (Day 11)",
        )
        print(f"wrote {psd_png} dominant_hz = {psd_info['dominant_hz']:.2f} Hz")
    except FileNotFoundError:
        print(f"skip PSD: monitor CSVs not found")
    try:
        dp_inv_info = plot_dp_and_inventory(args.run_dir, dp_png, inv_png,
                                            prefix="V_3D_DEM",
                                            label="V_3d_dem (Day 11)")
        print(f"wrote {dp_png} dP range "
              f"{dp_inv_info['dP_min']:.1f}..{dp_inv_info['dP_max']:.1f} Pa")
    except FileNotFoundError:
        print(f"skip dP/inventory: monitor CSVs not found")
    if pvd.exists():
        try:
            cfl_df = check_max_cfl(args.run_dir, pvd, dx_min_m, cfl_csv,
                                    run_name=manifest["run_name"])
            print(f"wrote {cfl_csv} max_CFL = {cfl_df['CFL'].max():.3f}")
        except Exception as exc:
            print(f"skip CFL check: {exc}")


if __name__ == "__main__":
    main()
