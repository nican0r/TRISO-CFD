"""Day-13 D_sweep13 post-processing: per-axis fan plots of ΔP, inlet-pressure
PSD peak frequency, and spout-core centerline v_g.

Reads the sweep layout from ``cases/D_sweep13/manifest.json``, loads each
case's monitor CSVs via ``src.post.read_monitors.read_monitor`` and the
centerline VTU field via ``src.post.read_vtk``.  Cases whose output is not
yet present are silently skipped, so this script can be run before all 12
AWS Batch array shards finish (produces partial fan plots useful for
mid-sweep sanity checks).

Headless-safe (prefixes MPLBACKEND=Agg if unset).  Three figures are
written per axis: ``results/fig_d13_D_sweep_dP_axis-<name>.png`` (bed ΔP
vs the swept value), ``..._psd_axis-<name>.png`` (dominant PSD peak), and
``..._vg_axis-<name>.png`` (centerline v_g profile).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from src.post.psd import welch_psd  # noqa: E402
from src.post.read_monitors import read_monitor  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SWEEP_DIR = REPO_ROOT / "cases" / "D_sweep13"
DEFAULT_OUT_DIR = REPO_ROOT / "results"
P_ATM = 101_325.0


def _axis_sort_key(case: dict) -> float | str:
    """Return the swept value for an axis case (used to sort fan-plot points).

    For numeric axes (flow, density, restitution) the sweep value is the
    scalar; for categorical axes (gas, drag) we keep the case index so the
    plot order follows the sweep enumeration.
    """
    axis = case["axis"]
    if axis == "flow":
        return float(case["U_over_U_ms"])
    if axis == "density":
        return float(case["rho_p_kg_m3"])
    if axis == "restitution":
        return float(case["mppic_coeff_en1"])
    return float(case["case_index"])


def _case_label_short(case: dict) -> str:
    axis = case["axis"]
    if axis == "flow":
        return f"U/U_ms={case['U_over_U_ms']:.1f}"
    if axis == "gas":
        return str(case["gas_case"])
    if axis == "density":
        return f"{case['rho_p_kg_m3']:.0f} kg/m^3"
    if axis == "drag":
        return str(case["drag_type"])
    if axis == "restitution":
        return f"en1={case['mppic_coeff_en1']:.2f}"
    return "baseline"


def _case_monitor(sweep_dir: Path, case_idx: int, name: str) -> Path | None:
    """Return the first existing monitor path for a case index.

    MFiX writes monitors as ``<MONITOR_NAME>.csv`` in the run dir; some
    revisions use upper-case filenames (``.CSV``) depending on run-name
    casing.  Returns None if neither variant is present.
    """
    case_dir = sweep_dir / f"case_{case_idx:02d}"
    for suffix in (".csv", ".CSV"):
        p = case_dir / f"{name}{suffix}"
        if p.exists():
            return p
    return None


def _axis_metrics(sweep_dir: Path, cases: list[dict],
                   t_startup_s: float, monitor_dt_s: float) -> pd.DataFrame:
    """Compute per-case summary metrics (mean ΔP, PSD peak, mean |v_g| at mid-bed).

    Any case whose monitor files are missing is reported as NaN rather
    than skipped; the plotting routines then drop NaN points.
    """
    rows: list[dict] = []
    for c in cases:
        idx = int(c["case_index"])
        p_inlet = _case_monitor(sweep_dir, idx, "V_3D_P_INLET")
        p_top = _case_monitor(sweep_dir, idx, "V_3D_P_TOP_BED")
        v_cl = _case_monitor(sweep_dir, idx, "V_3D_CENTERLINE_VG")
        dP_mean = np.nan
        psd_peak_hz = np.nan
        vg_cl_mean = np.nan
        if p_inlet is not None and p_top is not None:
            pin = read_monitor(p_inlet).dropna()
            ptop = read_monitor(p_top).dropna()
            df = pd.DataFrame({"pin": pin["p_g"], "ptop": ptop["p_g"]}).dropna()
            df = df.loc[df.index >= t_startup_s]
            if len(df):
                dP_mean = float((df["ptop"] - df["pin"]).mean())
                sig = (df["pin"] - P_ATM).to_numpy()
                if len(sig) > 16:
                    res = welch_psd(sig, fs_hz=1.0 / monitor_dt_s)
                    psd_peak_hz = float(res.dominant_hz)
        if v_cl is not None:
            df = read_monitor(v_cl).dropna()
            df = df.loc[df.index >= t_startup_s]
            vcol = next((c for c in df.columns if c.startswith("v_g")), None)
            if vcol is not None and len(df):
                vg_cl_mean = float(df[vcol].mean())
        rows.append({
            "case_index": idx,
            "axis": c["axis"],
            "label": _case_label_short(c),
            "sort_key": _axis_sort_key(c),
            "dP_bed_Pa_mean": dP_mean,
            "psd_peak_hz": psd_peak_hz,
            "vg_centerline_mean_m_s": vg_cl_mean,
        })
    return pd.DataFrame(rows)


def _plot_axis_metric(df: pd.DataFrame, axis: str, metric: str,
                       ylabel: str, title: str,
                       out_path: Path) -> bool:
    """Scatter one metric vs the axis sort_key; return True if any point was plotted."""
    rows = df[df["axis"].isin({axis, "baseline"})].sort_values("sort_key")
    valid = rows.dropna(subset=[metric])
    if valid.empty:
        return False
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for _, r in rows.iterrows():
        marker = "D" if r["axis"] == "baseline" else "o"
        color = "k" if r["axis"] == "baseline" else "C0"
        if pd.isna(r[metric]):
            continue
        ax.plot(r["sort_key"], r[metric], marker=marker, ms=7, color=color)
        ax.annotate(r["label"], (r["sort_key"], r[metric]),
                    xytext=(4, 4), textcoords="offset points", fontsize=8)
    ax.set_xlabel(f"swept value (axis = {axis})")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return True


def plot_axis_fans(sweep_dir: Path, out_dir: Path,
                    t_startup_s: float, monitor_dt_s: float) -> dict:
    """Emit the three required per-axis fan plots and the summary CSV."""
    manifest = json.loads((sweep_dir / "manifest.json").read_text())
    cases = manifest["cases"]
    df = _axis_metrics(sweep_dir, cases, t_startup_s, monitor_dt_s)
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_dir / "fig_d13_D_sweep_summary.csv", index=False)

    axes_written: dict[str, list[str]] = {}
    for axis in ("flow", "gas", "density", "drag", "restitution"):
        for metric, ylabel, suffix in (
            ("dP_bed_Pa_mean",
             r"$\langle \Delta P_{bed} \rangle$ [Pa]",
             "dP"),
            ("psd_peak_hz",
             "inlet-pressure PSD peak [Hz]",
             "psd"),
            ("vg_centerline_mean_m_s",
             "centerline $\\langle v_g \\rangle$ at mid-bed [m/s]",
             "vg"),
        ):
            out_path = out_dir / f"fig_d13_D_sweep_{suffix}_axis-{axis}.png"
            title = (
                f"Day-13 D_sweep13: axis={axis} (window t >= {t_startup_s:.1f} s)"
            )
            ok = _plot_axis_metric(df, axis, metric, ylabel, title, out_path)
            axes_written.setdefault(axis, []).append(
                f"{suffix}: {'wrote' if ok else 'skipped (no data)'}"
            )
    return {"n_cases": len(cases), "axes": axes_written}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sweep-dir", type=Path, default=DEFAULT_SWEEP_DIR)
    p.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    p.add_argument("--t-startup", type=float, default=1.0,
                   help="skip the startup window [s] before averaging")
    p.add_argument("--monitor-dt", type=float, default=1.0e-3,
                   help="MFiX monitor sampling period [s] (= 1 kHz default)")
    args = p.parse_args()
    info = plot_axis_fans(args.sweep_dir, args.out_dir,
                           t_startup_s=args.t_startup,
                           monitor_dt_s=args.monitor_dt)
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
