"""Re-plot existing simulated centerline v_g profiles against the measured
S1 Fig. 1 points (replaces the placeholder overlays, audit 2026-10-16).

Reads the time-averaged profiles already saved next to the Day-10/11
figures (no VTK re-read), interpolates each one at the 7 measured heights,
and writes results/fig_audit_centerline_vs_s1.{png,csv}.

    MPLBACKEND=Agg .venv/bin/python notes/compare_centerline_s1.py
"""
import os
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DIG = REPO_ROOT / "data" / "digitized"
RES = REPO_ROOT / "results"

# (label, csv, time-avg window as printed on the original figure title)
RUNS = [
    ("Day-10 R3 fixA PIC", RES / "fig_d10_V_3d_r3fixA_centerline_vg.csv",
     "t in [1.00, 7.00] s, 121 frames, r_sel 6.0 mm"),
    ("Day-11 CGP-DEM (pre-R4)", RES / "fig_d11_V_3d_dem_centerline_vg.csv",
     "t in [1.00, 2.60] s, 33 frames, r_sel 3.5 mm"),
    ("Day-10 R5d PIC (dt_max 5e-5)", RES / "fig_d10_V_3d_r5d_centerline_vg.csv",
     "t in [0.33, 0.50] s, 18 frames, r_sel 1.5 mm"),
]


def main():
    exp = pd.read_csv(DIG / "s1_fig1_centerline_vg_exp.csv", comment="#")
    tfm = pd.read_csv(DIG / "s1_fig1_centerline_vg_sim.csv", comment="#")
    fig, ax = plt.subplots(figsize=(7.2, 5.0))
    ax.plot(exp["v_g_m_s"], exp["y_m"] * 1e3, "o", color="C3", ms=6,
            label="S1 Fig. 1 experiment (Prandtl probe)", zorder=5)
    ax.plot(tfm["v_g_m_s"], tfm["y_m"] * 1e3, "--", color="C3", lw=1.0,
            alpha=0.7, label="S1 Fig. 1 ORNL TFM")
    rows = [{"run": "ORNL TFM (S1)", "window": "n/a",
             **{f"z{z*1e3:.1f}mm": v for z, v in zip(
                 exp["y_m"], np.interp(exp["y_m"], tfm["y_m"], tfm["v_g_m_s"]))}}]
    for (label, csv, window), color in zip(RUNS, ("C0", "C2", "C1")):
        df = pd.read_csv(csv, comment="#").sort_values("y_m")
        df = df[df["y_m"] > 0.0]  # stub + orifice-plane rows are cut-cell noise
        ax.plot(df["v_g_m_s"], df["y_m"] * 1e3, lw=1.6, color=color,
                label=f"{label} ({window})")
        vi = np.interp(exp["y_m"], df["y_m"], df["v_g_m_s"])
        rows.append({"run": label, "window": window,
                     **{f"z{z*1e3:.1f}mm": v for z, v in zip(exp["y_m"], vi)}})
    rows.insert(0, {"run": "S1 experiment", "window": "n/a",
                    **{f"z{z*1e3:.1f}mm": v for z, v in zip(exp["y_m"], exp["v_g_m_s"])}})
    table = pd.DataFrame(rows)
    table.to_csv(RES / "fig_audit_centerline_vs_s1.csv", index=False, float_format="%.2f")
    ax.set_ylim(0, 80)
    ax.set_xlim(-1, 32)
    ax.axhline(40.0, color="k", lw=0.5, ls=":", alpha=0.5)
    ax.text(31, 41, "cone top", ha="right", va="bottom", fontsize=8, alpha=0.6)
    ax.set_xlabel("time-averaged centerline axial gas velocity [m/s]")
    ax.set_ylabel("height above orifice [mm]")
    ax.set_title("Centerline v_g vs S1 Fig. 1 measurement (30 m/s, 54.5 g)\n"
                 "averaging windows in legend; R3/Day-11 pre-date the R4 jet fix; "
                 "R5d window is short (0.17 s)",
                 fontsize=10)
    ax.legend(fontsize=7.5, loc="upper right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(RES / "fig_audit_centerline_vs_s1.png", dpi=130)
    print(table.to_string(index=False, float_format=lambda v: f"{v:.1f}"))


if __name__ == "__main__":
    main()
