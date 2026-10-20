"""Day-10 R4 PIC: produce centerline V_g, dP, and PSD figures from the
monitor CSVs ONLY (no VTU reads).  Used after the AWS Batch run reached
t = 0.521 s (batch_wallclock timeout) and the project's standard plotter
hangs on the ~141 BACKGROUND VTU frames.

Run from the repo root:
    MPLBACKEND=Agg .venv/bin/python notes/plot_d10_r4_from_csv.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import welch

RUN_DIR = Path("cases/V_3d/day10/aws_out")
OUT_DIR = Path("results")


def read_monitor(path: Path) -> np.ndarray:
    """Parse a MFiX monitor CSV (space-separated, '#' comments, header row)."""
    rows: list[list[float]] = []
    for line in path.read_text().splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith('"'):
            continue
        parts = [p for p in s.split(",") if p.strip()]
        try:
            rows.append([float(parts[0]), float(parts[1])])
        except (ValueError, IndexError):
            continue
    return np.asarray(rows)


def main() -> None:
    manifest = json.loads((RUN_DIR / "manifest.json").read_text())
    monitor_dt_s = float(manifest.get("monitor_dt_s", 1e-3))
    H_mid_m = float(manifest.get("H_static_m", 0.0322)) * 0.5

    vg = read_monitor(RUN_DIR / "V_3D_CENTERLINE_VG.csv")
    p_in = read_monitor(RUN_DIR / "V_3D_P_INLET.csv")
    p_top = read_monitor(RUN_DIR / "V_3D_P_TOP_BED.csv")

    t_end = float(vg[-1, 0])
    print(f"loaded: vg[{len(vg)}]  p_in[{len(p_in)}]  p_top[{len(p_top)}]")
    print(f"t range: 0 .. {t_end:.4f} s  (tstop target was 5.0 s)")

    # ----- Centerline V_g vs time -----
    t_startup = 0.1
    settled = vg[vg[:, 0] > t_startup, 1]
    vg_mean, vg_std = float(np.mean(settled)), float(np.std(settled))

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(vg[:, 0] * 1000, vg[:, 1], lw=0.7, color="steelblue",
            label=f"R4 (dx=1mm, R_stub=R_i, 32 vCPU, t_sim={t_end:.3f} s)")
    ax.axhline(y=vg_mean, color="red", ls="--",
               label=f"<V_g>_(t>0.1s) = {vg_mean:.2f} +/- {vg_std:.2f} m/s")
    ax.axhline(y=2.4, color="gray", ls=":", label="R3 (Fix A only): 2.4 m/s")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel(f"Centerline v_g at y = {H_mid_m*1000:.1f} mm (mid-bed) [m/s]")
    ax.set_title("Day-10 R4 PIC: centerline gas velocity at mid-bed\n"
                 "(simulation terminated at t = 0.521 s on batch_wallclock)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig_d10_V_3d_centerline_vg.png", dpi=100)
    plt.close(fig)
    pd.DataFrame({"t_s": vg[:, 0], "v_g_m_s": vg[:, 1]}).to_csv(
        OUT_DIR / "fig_d10_V_3d_centerline_vg.csv", index=False
    )
    print(f"wrote fig_d10_V_3d_centerline_vg  <V_g>={vg_mean:.2f} m/s")

    # ----- dP = p_inlet - p_top vs time -----
    n = min(len(p_in), len(p_top))
    t_dp = p_in[:n, 0]
    dp = p_in[:n, 1] - p_top[:n, 1]
    dp_settled = dp[t_dp > t_startup]
    dp_mean, dp_std = float(np.mean(dp_settled)), float(np.std(dp_settled))

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(t_dp * 1000, dp, lw=0.6, color="darkorange", label="p_inlet - p_top")
    ax.axhline(y=-900.0, color="red", ls="--",
               label="Paper target: -900 Pa (hydrostatic head)")
    ax.axhline(y=dp_mean, color="green", ls=":",
               label=f"<dP>_(t>0.1s) = {dp_mean:.1f} +/- {dp_std:.1f} Pa")
    ax.set_xlabel("Time [ms]")
    ax.set_ylabel("dP = p_inlet - p_top [Pa]")
    ax.set_title("Day-10 R4 PIC: bed pressure drop")
    ax.grid(True, alpha=0.3)
    ax.legend()
    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig_d10_V_3d_dP.png", dpi=100)
    plt.close(fig)
    pd.DataFrame({
        "t_s": t_dp,
        "p_inlet_Pa": p_in[:n, 1],
        "p_top_Pa": p_top[:n, 1],
        "dP_Pa": dp,
    }).to_csv(OUT_DIR / "fig_d10_V_3d_dP.csv", index=False)
    print(f"wrote fig_d10_V_3d_dP  <dP>={dp_mean:.1f} Pa (target -900 Pa)")

    # ----- Welch PSD of inlet pressure -----
    mask = p_in[:, 0] > t_startup
    sig = p_in[mask, 1] - float(np.mean(p_in[mask, 1]))
    fs = 1.0 / monitor_dt_s
    nperseg = min(256, max(32, len(sig) // 4))
    f_hz, psd = welch(sig, fs=fs, nperseg=nperseg, detrend="linear")
    # dominant non-DC bin
    nonzero = np.argmax(psd[1:]) + 1
    f_dom = float(f_hz[nonzero])
    df = fs / nperseg

    fig, ax = plt.subplots(figsize=(9, 5))
    ax.semilogy(f_hz, psd, lw=0.9, color="purple")
    ax.axvspan(17, 25, color="red", alpha=0.25,
               label="17-25 Hz (attributed to S2; unverified)")
    ax.axvline(f_dom, color="green", ls="--",
               label=f"Dominant: {f_dom:.1f} Hz")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("PSD [Pa^2 / Hz]")
    ax.set_title(f"Day-10 R4 PIC: inlet pressure Welch PSD\n"
                 f"(window {sig.size * monitor_dt_s:.3f} s, df = {df:.2f} Hz)")
    ax.grid(True, alpha=0.3, which="both")
    ax.legend()
    plt.tight_layout()
    fig.savefig(OUT_DIR / "fig_d10_V_3d_psd.png", dpi=100)
    plt.close(fig)
    print(f"wrote fig_d10_V_3d_psd  dominant = {f_dom:.2f} Hz (df = {df:.2f} Hz)")


if __name__ == "__main__":
    main()
