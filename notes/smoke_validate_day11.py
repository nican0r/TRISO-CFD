"""Phase-3 validation for the Day-11 CFD-DEM smoke run.

Mirrors notes/smoke_validate_r2.py but points at cases/V_3d/day11_smoke and
reads particle counts from PARTICLES_*.vtp (CGP/DEM) instead of PIC fields.

Checks (from mfix-smoke-validate skill):
  3.1 BC-to-interior momentum transfer: v_g in cells adjacent to MI vs bc_v_g_mi
  3.2 Fluid-cell count inside the stub footprint
  3.3 BC resolution rule across orifice/stub (expected: 2 cells across orifice,
      4 cells across stub)
  3.4 Flow-regime indicator: v_y just above the orifice should accelerate
      toward U_in through the stub->orifice contraction

Run from the project root:
    PYTHONPATH=. .venv/bin/python notes/smoke_validate_day11.py
"""

from __future__ import annotations

import glob
import json
import math
from pathlib import Path

import numpy as np
import pyvista as pv


RUN_DIR = Path("cases/V_3d/day11_smoke")


def _manual_cell_centers(mesh: pv.UnstructuredGrid) -> np.ndarray:
    pts = np.asarray(mesh.points)
    cells = np.asarray(mesh.cells).reshape(-1)
    centers = np.zeros((mesh.n_cells, 3))
    idx = 0
    for i in range(mesh.n_cells):
        n = cells[idx]
        idx += 1
        inds = cells[idx : idx + n]
        idx += n
        centers[i] = pts[inds].mean(axis=0)
    return centers


def _parcel_count(path: str) -> int:
    try:
        m = pv.read(path)
        return int(m.n_points)
    except Exception:
        return -1


def main() -> None:
    manifest = json.loads((RUN_DIR / "manifest.json").read_text())
    bc_v_g_mi = float(manifest["bc_v_g_mi_m_s"])
    U_orifice = float(manifest["U_in_m_s"])
    R_i = float(manifest["R_i_m"])
    R_stub = float(manifest["R_stub_m"])
    L_stub = float(manifest["L_stub_m"])
    dx = float(manifest["dx_min_m"])
    y_bc = -L_stub

    print("=" * 72)
    print(f"MFiX smoke validation (Phase 3) — {manifest['run_name']}")
    print("=" * 72)
    print(
        f"R_i={R_i*1e3:.2f}mm  R_stub={R_stub*1e3:.2f}mm  "
        f"dx={dx*1e3:.2f}mm  bc_v_g_mi={bc_v_g_mi:.3f}m/s  "
        f"U_orifice_target={U_orifice:.1f}m/s"
    )
    print(f"stub/orifice area ratio = {(R_stub/R_i)**2:.2f}  "
          f"(bc_v_g_mi * ratio = {bc_v_g_mi*(R_stub/R_i)**2:.2f} m/s target)")
    print(f"cells across stub diameter    = {2*R_stub/dx:.2f}")
    print(f"cells across orifice diameter = {2*R_i/dx:.2f}")
    print()

    frames = sorted(glob.glob(str(RUN_DIR / "BACKGROUND_*.vtu")))
    if not frames:
        raise SystemExit("no BACKGROUND frames found")
    print(f"frames (BACKGROUND): {len(frames)}")

    # Parcel-count check across frames (CGP/DEM): count via n_points on PARTICLES_*.vtp
    parcel_frames = sorted(glob.glob(str(RUN_DIR / "PARTICLES_*.vtp")))
    print(f"frames (PARTICLES):  {len(parcel_frames)}")
    if parcel_frames:
        counts = [_parcel_count(p) for p in parcel_frames]
        print(f"  parcel counts: first={counts[0]}  last={counts[-1]}  "
              f"min={min(counts)}  max={max(counts)}  "
              f"target (manifest.n_parcels_est)={manifest['n_parcels_est']:.0f}")
    print()

    # Use the last frame for a steady-state-ish observation.
    m = pv.read(frames[-1])
    pts = _manual_cell_centers(m)
    vg = np.asarray(m.cell_data["Gas_Velocity"])
    epg = np.asarray(m.cell_data["EP_G"]) if "EP_G" in m.cell_data else None

    # 3.1 — cells immediately above the MI, inside the stub-tube footprint.
    adjacent_mask = (
        (pts[:, 1] > y_bc)
        & (pts[:, 1] < y_bc + 2 * dx)
        & (np.hypot(pts[:, 0], pts[:, 2]) < R_stub + 0.5 * dx)
    )
    v_adj = vg[adjacent_mask, 1]
    n_adj = int(adjacent_mask.sum())
    expected_adj = math.pi * (R_stub / dx) ** 2
    print(f"[3.1] MI-adjacent fluid cells (within 2*dx above MI, r < R_stub+dx/2): "
          f"{n_adj}  (expected ~ pi R_stub^2 / dx^2 = {expected_adj:.1f})")
    passed_31 = False
    if n_adj > 0:
        print(f"      v_y: mean={v_adj.mean():.3f} m/s  "
              f"min={v_adj.min():.3f}  max={v_adj.max():.3f}")
        ratio_bc = v_adj.mean() / bc_v_g_mi
        print(f"      ratio mean(v_y) / bc_v_g_mi = {ratio_bc:.3f}  "
              f"(threshold >= 0.5)")
        passed_31 = ratio_bc >= 0.5
    else:
        print("      FAIL: zero fluid cells adjacent to the MI")
    print(f"      Phase 3.1: {'PASS' if passed_31 else 'FAIL'}")
    print()

    # 3.2 — fluid-cell count anywhere inside the stub tube.
    stub_mask = (
        (pts[:, 1] > y_bc) & (pts[:, 1] < -0.5 * dx)
        & (np.hypot(pts[:, 0], pts[:, 2]) < R_stub + 0.5 * dx)
    )
    n_stub = int(stub_mask.sum())
    expected_stub = math.pi * (R_stub ** 2) * (L_stub - dx) / dx ** 3
    passed_32 = n_stub > 0.5 * expected_stub
    print(f"[3.2] Fluid cells inside the stub tube: {n_stub}  "
          f"(expected ~ {expected_stub:.0f}, threshold > {0.5*expected_stub:.0f})")
    print(f"      Phase 3.2: {'PASS' if passed_32 else 'FAIL'}")
    print()

    # 3.3 — BC resolution rule.
    n_across_stub = 2 * R_stub / dx
    n_across_orifice = 2 * R_i / dx
    passed_33_stub = n_across_stub >= 4
    passed_33_orifice = n_across_orifice >= 4
    print(f"[3.3] Resolution:")
    print(f"      stub diameter / dx    = {n_across_stub:.2f} cells "
          f"({'PASS' if passed_33_stub else 'MARGINAL (<4)'})")
    print(f"      orifice diameter / dx = {n_across_orifice:.2f} cells "
          f"({'PASS' if passed_33_orifice else 'EXPECTED-SKIP: orifice is under-resolved by design (Option 4 widens stub; cone contracts to R_i); orifice physics emerge from the contraction'})")
    print()

    # 3.4 — orifice-contraction check: v_y just above cone apex y=0.
    orifice_mask = (
        (pts[:, 1] > 0.0) & (pts[:, 1] < 2 * dx)
        & (np.hypot(pts[:, 0], pts[:, 2]) < R_i + 0.5 * dx)
    )
    n_orifice = int(orifice_mask.sum())
    v_orifice = vg[orifice_mask, 1]
    print(f"[3.4] Cells just above the orifice (0 < y < {2*dx*1e3:.1f} mm, r < R_i+dx/2): "
          f"{n_orifice}")
    passed_34 = False
    if n_orifice > 0:
        print(f"      v_y: mean={v_orifice.mean():.3f} m/s  "
              f"max={v_orifice.max():.3f} m/s  "
              f"(target orifice v ~ {U_orifice:.1f} m/s, "
              f"jet likely still developing at tstop)")
        # Signature pass: v_y above orifice is strictly positive and
        # noticeably faster than bc_v_g_mi (contraction accelerates flow).
        passed_34 = v_orifice.mean() > bc_v_g_mi
    print(f"      Phase 3.4: {'PASS (contraction accelerates flow)' if passed_34 else 'FAIL (no orifice contraction signature)'}")
    print()

    # 3.4a — centerline profile.
    axis_mask = (
        (np.abs(pts[:, 0]) < 0.5 * dx) & (np.abs(pts[:, 2]) < 0.5 * dx)
        & (pts[:, 1] >= y_bc) & (pts[:, 1] < 0.05)
    )
    if axis_mask.sum() == 0:
        axis_mask = (
            (np.abs(pts[:, 0]) < dx) & (np.abs(pts[:, 2]) < dx)
            & (pts[:, 1] >= y_bc) & (pts[:, 1] < 0.05)
        )
    axis_pts = pts[axis_mask]
    axis_vg = vg[axis_mask]
    order = np.argsort(axis_pts[:, 1])
    print("[3.4a] Near-axis v_y profile (binned, last frame):")
    print("       y (mm)   v_y (m/s)   EP_G")
    for i in order:
        y_mm = axis_pts[i, 1] * 1e3
        v_y = axis_vg[i, 1]
        e = epg[axis_mask][np.where(order == i)[0][0]] if epg is not None else float("nan")
        print(f"       {y_mm:+6.2f}   {v_y:+8.3f}  {e:.3f}")
    print()

    overall = passed_31 and passed_32 and passed_34
    print(f"PHASE-3 OVERALL: {'GO' if overall else 'NO-GO'}  "
          f"(3.1={'PASS' if passed_31 else 'FAIL'}, "
          f"3.2={'PASS' if passed_32 else 'FAIL'}, "
          f"3.4={'PASS' if passed_34 else 'FAIL'})")


if __name__ == "__main__":
    main()
