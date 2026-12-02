"""Model vs the rig experiment of one session, processed the way the experiment was.

The 2026-11-09 comparison scored the model's own synthetic PIV (0.1 mm/px, 2 ms pairs, its own
window and wall box) against the experiment. This module puts the model through the experiment's
processing instead:

  frames  Window S. Renders a rig case's PIV frames (src/post/piv_c26.render, side view) into the
          camera of one experiment run of the matching condition: same image size, px/mm, axis
          column and lip row (the column mask's bottom edge = the rim top), and that run's cone mask
          applied. Writes the frame pairs in piv_prep.py's layout (00001.png = pair 1 A, 00002.png =
          pair 1 B, ...) with pairs.csv, plus a spout_window.csv row (axis vertical through the
          run's axis at the lip, bed surface = the model's) and a piv_config.csv row, so that
          src/experiment/matlab/run_piv_all.m and make_piv_maps.m give the model's window maps
          with the experiment's PIVlab settings, window, grid, mask and gap handling.
  wall    Window W. The experiment measures the layer of balls on the front glass over its W ROI.
          The ROI is mapped onto the cone wall (rows -> distance along the wall from the calibration
          patch centre, cols -> distance across), and the model's wall-layer parcels inside it give
          the time-mean velocity in the wall plane per cell; the median over the cells of
          |time-mean| is the experiment's median_meanvel.
  compare After the MATLAB step: CC, SSI and MSE (piv_c26's C26 metrics) of each model window map
          against each experiment replicate and the replicate mean, on the cells valid in both, and
          the W medians against the experiment's.

    .venv/bin/python -m src.post.piv_rig_expmatch frames a1 --exp-results <exp results dir> \\
        --exp-raw ~/Downloads --out-frames <dir> --out-results <dir>
    .venv/bin/python -m src.post.piv_rig_expmatch wall a1 --out-results <dir>
    .venv/bin/python -m src.post.piv_rig_expmatch compare --exp-results <dir> --out-results <dir>

Settings: params/piv_rig_expmatch.yaml. Case runs: cases/PIV_rig_3d/<case>/aws_out.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

from src.post import piv_c26 as P

PARAMS = P.REPO / "params" / "piv_rig_expmatch.yaml"
CASES = P.REPO / "cases" / "PIV_rig_3d"


def load():
    return yaml.safe_load(PARAMS.read_text())


def case_run(case):
    run = CASES / case / "aws_out"
    return run, json.loads((run / "manifest.json").read_text())


def read_csv(path):
    return {r["run"]: r for r in csv.DictReader(open(path))}


def write_row(path, row):
    """Add or replace the row of row['run'] in a csv keyed by 'run'."""
    rows = read_csv(path) if Path(path).exists() else {}
    rows[row["run"]] = row
    fields = list(dict.fromkeys(k for r in rows.values() for k in r))
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])


# ---- window S ---------------------------------------------------------------------------------
def bed_surface(frames, read_vtk_xml, max_speed):
    sm = P.load_params()["spout_map"]
    ys = []
    for _, f in frames:
        d = read_vtk_xml(f)
        ys.append(P.bed_surface(d["coordinates"], sm["bed_surface_percentile"],
                                float(sm["bed_surface_annulus_r_min_m"]), d["Velocity"], max_speed))
    return float(np.median(ys))


def _render_one(job):
    f, path, origin, shape, pixel_m, intensity, mask = job
    if Path(path).exists():
        return 0
    _, read_vtk_xml = P._vtk_readers()
    d = read_vtk_xml(f)
    img, _ = P.render(d["coordinates"], d["Diameter"], origin, shape, pixel_m)
    a = np.clip(np.rint(np.flipud(img) * intensity), 0, 255).astype(np.uint8)   # top row first
    a[mask] = 0
    Image.fromarray(a).save(path)
    return 1


def cmd_frames(a, cfg):
    sp = cfg["spout"]
    c = cfg["cases"][a.case]
    ref = read_csv(Path(a.exp_results) / "spout_window.csv")[c["camera_run"]]
    run, m = case_run(a.case)
    read_pvd, read_vtk_xml = P._vtk_readers()
    frames = P.piv_frames(run, m)
    px_mm = float(ref["px_per_mm"]); pixel_m = 1e-3 / px_mm
    lip = float(ref["lip_row"]); xc = float(ref["axis_a"]) * lip + float(ref["axis_b"])
    W, H = sp["image_size_px"]
    y_lip = float(sp["y_lip_m"])
    origin = (-(xc + 0.5) * pixel_m, y_lip + (lip - H + 0.5) * pixel_m)   # render(): lower-left corner
    cr = c["camera_run"].split("_")[0]
    mask_file = Path(a.exp_raw).expanduser() / cr / f"mask_{c['camera_run']}_cone.png"
    mask = np.asarray(Image.open(mask_file).convert("L")) > 127
    if mask.shape != (H, W):
        sys.exit(f"{mask_file} is {mask.shape[1]}x{mask.shape[0]}, expected {W}x{H}")
    name = f"{a.case}_S"
    out = Path(a.out_frames) / a.case / f"{name}_out_cone"; out.mkdir(parents=True, exist_ok=True)
    raw = Path(a.out_frames) / a.case / "rendered"; raw.mkdir(parents=True, exist_ok=True)
    sel = frames[a.start:a.stop]
    jobs = [(f, raw / f"r{i + a.start:04d}.png", origin, (H, W), pixel_m, sp["intensity"], mask)
            for i, (_, f) in enumerate(sel)]
    with Pool(a.procs) as pool:
        made = sum(pool.map(_render_one, jobs))
    print(f"{name}: rendered {made} new frames ({len(sel)} in range), {len(frames)} in the run")
    if any(not (raw / f"r{i:04d}.png").exists() for i in range(len(frames))):
        print("not all frames rendered yet; rerun to continue (pairs are written once all exist)")
        return
    # pairs, as piv_prep.py subtract --pairs: overlapping (frame k, frame k + stride)
    k_s = int(sp["pair_stride"]); t0 = frames[0][0]; rows = []
    for k in range(len(frames) - k_s):
        p = k + 1
        shutil.copyfile(raw / f"r{k:04d}.png", out / f"{2 * p - 1:05d}.png")
        shutil.copyfile(raw / f"r{k + k_s:04d}.png", out / f"{2 * p:05d}.png")
        ta, tb = frames[k][0] - t0, frames[k + k_s][0] - t0
        rows.append(f"{p},{2 * p - 1:05d}.png,{2 * p:05d}.png,{ta:.5f},{tb:.5f},{(tb - ta) * 1e3:.3f}")
    (out / "pairs.csv").write_text("pair,file_a,file_b,t_a_s,t_b_s,dt_ms\n" + "\n".join(rows) + "\n")
    y_s = bed_surface(frames, read_vtk_xml, float(sp["bed_surface_max_speed_m_s"]))
    bed_row = lip + (y_lip - y_s) * 1e3 * px_mm
    res = Path(a.out_results); res.mkdir(parents=True, exist_ok=True)
    write_row(res / "spout_window.csv", dict(
        run=name, px_per_mm=f"{px_mm:.3f}", axis_a="0.000000", axis_b=f"{xc:.2f}", roll_deg="0.00",
        bed_surface_row=f"{bed_row:.1f}", window_top_row=f"{bed_row - float(ref['H_mm']) * px_mm:.1f}",
        R_c_mm=ref["R_c_mm"], H_mm=ref["H_mm"], grid_nrow=ref["grid_nrow"], grid_ncol=ref["grid_ncol"],
        lip_row=f"{lip:.0f}", bed_surface_mm=f"{y_s * 1e3:.2f}", camera_run=c["camera_run"],
        clip=str(run)))
    write_row(res / "piv_config.csv", dict(
        run=name, window="S", frames_folder=str(out), mask_file=str(mask_file), dt_file=str(out / "pairs.csv"),
        px_per_mm=f"{px_mm:.3f}", roi_xywh="",
        notes=f"model {a.case} ({m['flow_slpm']} slpm) rendered in the camera of {c['camera_run']}; "
              f"{len(rows)} pairs at {k_s * float(m['piv_frame_dt_s']) * 1e3:.1f} ms over "
              f"{frames[0][0]:.3f}-{frames[-1][0]:.3f} s"))
    print(f"{name}: {len(rows)} pairs -> {out}; bed surface {y_s * 1e3:.2f} mm = row {bed_row:.1f} "
          f"(experiment {c['camera_run']}: row {ref['bed_surface_row']})")


# ---- window W ---------------------------------------------------------------------------------
def wall_box(w, cond, y_s):
    """The W ROI on the model's cone wall. Rows -> distance along the wall below the line where the bed
    surface meets the glass (measured per condition in the experiment's frames), cols -> distance
    across from the patch centre. Returns the along-wall range s [m] (up +, from the bed surface),
    the across range [m] and the matching heights above the orifice [m] for a model surface y_s."""
    r0, r1 = w["roi_rows_px"]; c0, c1 = w["roi_cols_px"]; rs = w["bed_surface_row_px"][cond]
    s_hi, s_lo = -(r0 - rs) / w["px_per_mm_along"] * 1e-3, -(r1 - rs) / w["px_per_mm_along"] * 1e-3
    q_lo = (c0 - w["patch_center_col_px"]) / w["px_per_mm_across"] * 1e-3
    q_hi = (c1 - w["patch_center_col_px"]) / w["px_per_mm_across"] * 1e-3
    ca = np.cos(np.radians(w["cone_half_angle_deg"]))
    return (s_lo, s_hi), (q_lo, q_hi), (y_s + s_lo * ca, y_s + s_hi * ca)


def cmd_wall(a, cfg):
    w = cfg["wall"]
    run, m = case_run(a.case)
    _, read_vtk_xml = P._vtk_readers()
    frames = P.piv_frames(run, m)
    y_s = bed_surface(frames, read_vtk_xml, float(cfg["spout"]["bed_surface_max_speed_m_s"]))
    cond = cfg["cases"][a.case]["condition"]
    (s_lo, s_hi), (q_lo, q_hi), (y_lo, y_hi) = wall_box(w, cond, y_s)
    al = np.radians(w["cone_half_angle_deg"]); dp = float(m["d_p_m"]); bin_ = float(w["rho_bin_m"])
    pad = 2 * bin_
    data = []
    for _, f in frames:
        d = read_vtk_xml(f)
        x, y, z = d["coordinates"].T
        sel = (y > y_lo - pad) & (y < y_hi + pad)
        data.append((x[sel], y[sel], z[sel], d["Velocity"][sel]))
    # outermost centre radius per height bin over the whole window (the glass is fixed)
    X = np.concatenate([q[0] for q in data]); Y = np.concatenate([q[1] for q in data])
    Z = np.concatenate([q[2] for q in data]); rho_all = np.hypot(X, Z)
    edges = np.arange(y_lo - pad, y_hi + pad + bin_, bin_)
    ib = np.clip(np.digitize(Y, edges) - 1, 0, len(edges) - 2)
    rmax = np.array([np.percentile(rho_all[ib == i], 99.5) if (ib == i).sum() > 20 else np.nan
                     for i in range(len(edges) - 1)])
    yb = 0.5 * (edges[1:] + edges[:-1]); ok = np.isfinite(rmax)
    rfit = np.polyfit(yb[ok], rmax[ok], 1)                     # straight cone wall over the box
    cell = float(w["cell_m"])
    ns = int(np.ceil((s_hi - s_lo) / cell)); nq = int(np.ceil((q_hi - q_lo) / cell))
    su = np.zeros((ns, nq)); sv = np.zeros((ns, nq)); cnt = np.zeros((ns, nq))
    yc = y_s; n_par = []                                                       # s = 0 at the bed surface
    for x, y, z, v in data:
        rho = np.hypot(x, z); phi = np.arctan2(x, w["front_sign"] * z)          # 0 = facing the camera
        layer = rho >= np.polyval(rfit, y) - w["layer_dp"] * dp
        s = (y - yc) / np.cos(al)                                              # along the wall, up +
        q = rho * phi                                                          # across, arc length
        inb = layer & (y >= y_lo) & (y <= y_hi) & (q >= q_lo) & (q <= q_hi) & (np.abs(phi) < np.pi / 2)
        e_rho = np.stack([x / rho, np.zeros_like(x), z / rho], 1)
        e_y = np.array([0.0, 1.0, 0.0])
        e_s = np.cos(al) * e_y + np.sin(al) * e_rho                            # up the wall
        # across the wall, increasing phi (x = rho sin phi, z = front_sign rho cos phi)
        e_q = np.stack([np.cos(phi), np.zeros_like(x), -w["front_sign"] * np.sin(phi)], 1)
        vs = (v * e_s).sum(1); vq = (v * e_q).sum(1)
        i = np.clip(((s - s_lo) / cell).astype(int), 0, ns - 1)[inb]
        j = np.clip(((q - q_lo) / cell).astype(int), 0, nq - 1)[inb]
        np.add.at(su, (i, j), vs[inb]); np.add.at(sv, (i, j), vq[inb]); np.add.at(cnt, (i, j), 1)
        n_par.append(inb.sum())
    with np.errstate(invalid="ignore"):
        ms, mq = su / cnt, sv / cnt
    mag = np.hypot(ms, mq)
    res = dict(case=a.case, flow_slpm=m["flow_slpm"], bed_surface_mm=y_s * 1e3, y_lo_mm=y_lo * 1e3, y_hi_mm=y_hi * 1e3,
               across_mm=f"{q_lo * 1e3:.1f}..{q_hi * 1e3:.1f}", frames=len(frames),
               t0_s=frames[0][0], t1_s=frames[-1][0], parcels_per_frame=float(np.mean(n_par)),
               cells_with_data=int((cnt > 0).sum()), cells=int(cnt.size),
               median_meanvel_mm_s=float(np.nanmedian(mag) * 1e3),
               mean_down_along_wall_mm_s=float(-np.nansum(su) / np.nansum(cnt) * 1e3),
               wall_radius_mm_at_box=f"{np.polyval(rfit, y_lo) * 1e3:.2f}..{np.polyval(rfit, y_hi) * 1e3:.2f}")
    outp = Path(a.out_results); outp.mkdir(parents=True, exist_ok=True)
    rows = {}
    f = outp / "wall_model.csv"
    if f.exists():
        rows = {r["case"]: r for r in csv.DictReader(open(f))}
    rows[a.case] = {k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in res.items()}
    with open(f, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(res)); wr.writeheader()
        for k in sorted(rows):
            wr.writerow(rows[k])
    print({k: rows[a.case][k] for k in res})


# ---- compare ----------------------------------------------------------------------------------
def load_map(path):
    return np.loadtxt(path, delimiter=",", comments="#")


def cmd_compare(a, cfg):
    mp = P.load_params()["metrics"]                     # C26 metric settings (params/piv_c26.yaml)
    E, R = Path(a.exp_results), Path(a.out_results)
    exp_sum = read_csv(E / "piv_summary.csv")
    wall = {r["case"]: r for r in csv.DictReader(open(R / "wall_model.csv"))} if (R / "wall_model.csv").exists() else {}
    out = []
    for case, c in cfg["cases"].items():
        mf = R / f"{case}_S_window_mean.csv"
        if not mf.exists():
            print(f"{case}: {mf.name} missing (run run_piv_all / make_piv_maps on {R}/piv_config.csv)")
            continue
        sim = load_map(mf)
        exps = {k: load_map(E / f"{c['condition']}{k}_S_window_mean.csv") for k in cfg["replicates"]}
        exps["mean"] = np.nanmean(np.stack(list(exps.values())), 0)
        for k, e in exps.items():
            v = np.isfinite(e) & np.isfinite(sim)
            met = P.map_metrics(np.where(v, e, 0.0), np.where(v, sim, 0.0), mp)   # SSI over the filled maps
            row = dict(case=case, condition=c["condition"], exp=k, cells=int(v.sum()),
                       CC=float(np.corrcoef(e[v], sim[v])[0, 1]), SSI=met["SSI"],
                       MSE_m2_s2=float(np.mean((e[v] - sim[v]) ** 2)),
                       window_median_exp_mm_s=float(np.median(e[v]) * 1e3),
                       window_median_model_mm_s=float(np.median(sim[v]) * 1e3))
            if k == "mean":
                ew = [float(exp_sum[f"{c['condition']}{r}_W"]["median_meanvel_mm_s"]) for r in cfg["replicates"]
                      if f"{c['condition']}{r}_W" in exp_sum]
                row.update(wall_exp_median_meanvel_mm_s="/".join(f"{x:.2f}" for x in ew),
                           wall_model_median_meanvel_mm_s=wall.get(case, {}).get("median_meanvel_mm_s", ""))
            out.append(row)
    if not out:
        return
    fields = list(dict.fromkeys(k for r in out for k in r))
    with open(R / "compare.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader()
        for r in out:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
    for r in out:
        print(r)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("frames"); f.add_argument("case")
    f.add_argument("--exp-results", required=True); f.add_argument("--exp-raw", required=True)
    f.add_argument("--out-frames", required=True); f.add_argument("--out-results", required=True)
    f.add_argument("--start", type=int, default=0); f.add_argument("--stop", type=int, default=None)
    f.add_argument("--procs", type=int, default=4)
    w = sub.add_parser("wall"); w.add_argument("case"); w.add_argument("--out-results", required=True)
    c = sub.add_parser("compare"); c.add_argument("--exp-results", required=True)
    c.add_argument("--out-results", required=True)
    a = ap.parse_args(argv)
    cfg = load()
    {"frames": cmd_frames, "wall": cmd_wall, "compare": cmd_compare}[a.cmd](a, cfg)


if __name__ == "__main__":
    main()
