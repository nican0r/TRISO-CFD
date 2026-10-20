"""Phase-1–4 smoke validation for cases/D_sweep13_smoke_case00 (Day-13 R4).

Mirrors notes/smoke_validate_r3.py / smoke_validate_day11.py.  Reports:
  Phase 1 — deck validity (preprocessing complete, STL loaded, no fatal errors)
  Phase 2 — numerical stability (tstop reached, dt, NIT, max CFL, parcel count)
  Phase 3 — physical sanity (BC-to-interior v ratio, centerline V_g at bed mid,
            orifice cell resolution, EP_G floor, clip-event survey)
  Phase 4 — reports measured values for sign/magnitude check

Run:
  PYTHONPATH=. .venv/bin/python notes/smoke_validate_d13_case00.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pyvista as pv

SMOKE = Path("cases/D_sweep13_smoke_case00")
MFX = SMOKE / "V_3d_sweep.mfx"
LOG = SMOKE / "run.log"
TXT = SMOKE / "V_3D_SWEEP.TXT"
MAN = json.loads((SMOKE / "manifest.json").read_text())


def _manual_cell_centers(mesh: pv.UnstructuredGrid) -> np.ndarray:
    """Avoid PyVista cell_centers() hang on MFiX cut-cell VTUs (same as plot_V_3d_day10)."""
    pts = np.asarray(mesh.points)
    cells = mesh.cells.reshape(-1, 9)[:, 1:]  # VTK_HEXAHEDRON = 8 pts + leading count
    return pts[cells].mean(axis=1)


def latest_vtu() -> Path:
    files = sorted(SMOKE.glob("BACKGROUND_*.vtu"))
    if not files:
        raise FileNotFoundError("no BACKGROUND_*.vtu found")
    return files[-1]


def phase1_deck():
    print("\n=== Phase 1 — deck validity ===")
    log = LOG.read_text() if LOG.exists() else ""
    pre_ok = "PRE_PROCESSING COMPLETE" in log
    fatal = re.findall(r"ERROR STOP|Fatal error|FROM.*reported", log)
    stl_facets = re.search(r"Total number of facets.*=\s*(\d+)", log, re.IGNORECASE)
    print(f"  PRE_PROCESSING COMPLETE: {'PASS' if pre_ok else 'FAIL'}")
    print(f"  no fatal errors:         {'PASS' if not fatal else 'FAIL'} ({len(fatal)} hits)")
    if stl_facets:
        print(f"  STL facets loaded:       {stl_facets.group(1)}")
    # Parcel count
    pip_match = re.findall(r"PIP\s*=\s*(\d+)", log)
    seeded = re.search(r"TOTAL NUMBER OF PARTICLES SEEDED\s*[:=]\s*(\d+)", log)
    print(f"  parcels seeded (from log): {seeded.group(1) if seeded else 'N/A'}")
    return pre_ok and not fatal


def phase2_stability():
    print("\n=== Phase 2 — numerical stability ===")
    if not TXT.exists():
        print("  no V_3D_SWEEP.TXT yet"); return False
    lines = [l for l in TXT.read_text().splitlines() if l.strip() and l.lstrip()[0].isdigit()]
    if not lines:
        print("  TXT has no numeric step lines"); return False
    first = lines[0].split()
    last = lines[-1].split()
    try:
        t_end = float(last[0]); dt_end = float(last[1]); nit = int(last[3])
    except (ValueError, IndexError):
        print(f"  cannot parse last line: {last[:6]}"); return False
    print(f"  final step: t={t_end:.4g} s, dt={dt_end:.3g} s, NIT={nit}")
    dts = [float(l.split()[1]) for l in lines]
    print(f"  dt range: [{min(dts):.3g}, {max(dts):.3g}] s  (steps={len(lines)})")
    pip = re.findall(r"PIP\s*=\s*(\d+)", LOG.read_text())
    if pip:
        print(f"  final PIP: {pip[-1]}")
    return t_end >= MAN["tstop_s"] * 0.9


def phase3_physics():
    print("\n=== Phase 3 — physical sanity ===")
    vtu = latest_vtu()
    print(f"  reading {vtu.name}")
    m = pv.read(str(vtu))
    pts = _manual_cell_centers(m)
    vg = np.asarray(m.cell_data["Gas_Velocity"])
    epg = np.asarray(m.cell_data["EP_G"]).ravel() if "EP_G" in m.cell_data else None

    R_i = MAN["R_i_m"]; dx = MAN["dx_min_m"]
    cells_across = 2 * R_i / dx
    print(f"  orifice cell resolution: {cells_across:.1f} cells across (need >=4)  {'PASS' if cells_across >= 4 else 'FAIL'}")

    # BC adjacency: MI at y = -L_stub.  Orifice-equivalent footprint = circle of R_i at (x,z)=(0,0).
    y_bc = -MAN["L_stub_m"]
    r2 = pts[:, 0] ** 2 + pts[:, 2] ** 2
    mask_bc = (pts[:, 1] > y_bc) & (pts[:, 1] < y_bc + 3 * dx) & (r2 < R_i ** 2 * 1.5)
    v_bc = vg[mask_bc, 1]
    ratio = (v_bc.mean() / MAN["bc_v_g_mi_m_s"]) if len(v_bc) else 0.0
    print(f"  BC-adjacent cells (within 3dx, r<R_i*sqrt1.5): {len(v_bc)}")
    print(f"  mean v_y in BC-adjacent fluid = {v_bc.mean() if len(v_bc) else float('nan'):.3f} m/s "
          f"(bc_v_g = {MAN['bc_v_g_mi_m_s']} m/s, ratio = {ratio:.3f})  "
          f"{'PASS' if ratio >= 0.5 else 'FAIL'}")

    # Centerline V_g at bed mid (y = H_static/2 above the orifice, i.e. y=H_static/2)
    y_mid = MAN["H_static_m"] / 2
    mask_mid = (pts[:, 1] > y_mid - dx) & (pts[:, 1] < y_mid + dx) & (r2 < (2 * dx) ** 2)
    v_mid = vg[mask_mid, 1]
    print(f"  centerline cells at y~H_static/2={y_mid*1e3:.1f} mm: {len(v_mid)}")
    print(f"  centerline V_g mean = {v_mid.mean() if len(v_mid) else float('nan'):.2f} m/s  "
          f"(Day-10 R4 target ~22 m/s; S1 ~15 m/s)")

    # EP_G floor check
    if epg is not None:
        clip = (epg < 0.42 + 1e-6).sum()
        print(f"  EP_G min = {epg.min():.3f}  (clip floor 0.42; cells at clip = {clip})")
        orifice_mask = (pts[:, 1] > y_bc) & (pts[:, 1] < 0.0) & (r2 < R_i ** 2 * 1.5)
        epg_or = epg[orifice_mask]
        if len(epg_or):
            print(f"  EP_G in stub/orifice region: min={epg_or.min():.3f}, mean={epg_or.mean():.3f}")

    # Max |V| field-wide
    V = np.linalg.norm(vg, axis=1)
    print(f"  max |V| field-wide = {V.max():.1f} m/s")

    # Clip-event survey in log
    log = LOG.read_text() if LOG.exists() else ""
    clip_evts = len(re.findall(r"MAX_INLET_VEL_FAC", log))
    print(f"  MAX_INLET_VEL_FAC clip events in log: {clip_evts}")

    return ratio >= 0.5 and cells_across >= 4


def main():
    print(f"Smoke dir: {SMOKE}")
    print(f"  tstop={MAN['tstop_s']} s  nranks={MAN['nranks']}  cells={MAN['n_cells_total']}  dx={MAN['dx_min_m']*1e3:.2f} mm")
    print(f"  R_i={MAN['R_i_m']*1e3:.2f} mm  R_stub={MAN['R_stub_m']*1e3:.2f} mm  taper={MAN['taper_length_m']*1e3:.2f} mm")
    print(f"  bc_v_g={MAN['bc_v_g_mi_m_s']} m/s  U_in={MAN['U_in_m_s']} m/s")
    p1 = phase1_deck()
    p2 = phase2_stability()
    p3 = phase3_physics()
    print(f"\nOVERALL: Phase1={p1} Phase2={p2} Phase3={p3}")


if __name__ == "__main__":
    main()
