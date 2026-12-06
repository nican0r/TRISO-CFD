#!/usr/bin/env python3
"""One command for a PIV session of the spouted-bed rig: from the raw videos and hand-drawn column
masks to the config that run_piv_all.m reads.

    .venv/bin/python src/experiment/piv_session.py params/piv_sessions/<session>.yaml
    .venv/bin/python src/experiment/piv_session.py <session>.yaml --runs IS02_S --results experimental-results/_test
    .venv/bin/python src/experiment/piv_session.py <session>.yaml --steps config --no-cone

Steps (--steps, default all, in this order; each skips work already done unless --force):
  background  window S: bg_<run>.png (piv_prep.py background, median of the kept part of the clip)
  measure     window S: column axis, bed surface and comparison window -> <results>/spout_window.csv
              and spout_window_<run>.png overlays (spout_geometry.measure_run)
  masks       window S: mask_<run>_cone.png and mask_<run>_cone_check.png next to the column mask
              (skipped with --no-cone or cone_mask.enabled: false)
  frames      window S: background-subtracted, masked 4.17 ms pairs (piv_prep.py subtract --pairs)
              into <run>/<run>_out_cone (or <run>_out without the cone)
  config      <results>/piv_config.csv for run_piv_all.m (S and W runs, absolute paths); then prints
              the MATLAB call
--archive moves the selected runs' earlier results (<run>_piv.mat, maps, window files) from
<results> into <results>/archive/<timestamp>/ so run_piv_all redoes them (it skips finished runs).

Settings: params/piv_experiment.yaml. Session: params/piv_sessions/<session>.yaml (TEMPLATE.yaml).
Check the overlays before running the PIV: spout_window_<run>.png (axis, surface, window) and
mask_<run>_cone_check.png (red = masked, yellow = interface band).
"""
import argparse
import csv
import datetime as _dt
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))
import spout_geometry as sg  # noqa: E402

STEPS = ("background", "measure", "masks", "frames", "config")


# ---- inputs ---------------------------------------------------------------------------------
def resolve(p, root=None):
    p = Path(os.path.expanduser(str(p)))
    if not p.is_absolute() and root is not None:
        p = Path(os.path.expanduser(str(root))) / p
    return p


def rig_window(branch="piv-rig-model"):
    """R_c [mm] (params/geometry.yaml bed_piv_rig.D_c_m / 2; from `branch` if the working tree's
    geometry.yaml has no bed_piv_rig) and the window height and grid of the simulation's spout map
    (the digitized C26 Fig. 4 experiment panel at 14 slpm)."""
    rel = "params/geometry.yaml"
    geo = yaml.safe_load((REPO / rel).read_text()) or {}
    if "bed_piv_rig" not in geo:
        txt = subprocess.run(["git", "-C", str(REPO), "show", f"{branch}:{rel}"], capture_output=True,
                             text=True, check=True).stdout
        geo = yaml.safe_load(txt)
    R_c = 1e3 * float(geo["bed_piv_rig"]["D_c_m"]) / 2
    panel = REPO / "data" / "digitized" / "c26_fig4_exp_14slpm.csv"
    grid = np.loadtxt(panel, delimiter=",", comments="#").shape
    return R_c, 2 * R_c * grid[0] / grid[1], grid


def spout_runs(S, sel):
    root = S.get("raw_root", "~")
    out = {}
    for run, r in (S.get("runs") or {}).items():
        if sel and run not in sel:
            continue
        clip = resolve(r["clip"], root); mask = resolve(r["mask"], root); d = mask.parent
        out[run] = dict(r, clip=clip, mask=mask, dir=d, bg=d / f"bg_{run}.png",
                        cone=d / f"mask_{run}_cone.png", px=float(r["px_per_mm"]))
    return out


# ---- steps ----------------------------------------------------------------------------------
def step_background(runs, P, force):
    for run, r in runs.items():
        if r["bg"].exists() and not force:
            print(f"background {run}: {r['bg'].name} exists"); continue
        cmd = [sys.executable, str(HERE / "piv_prep.py"), "background", str(r["clip"]), str(r["bg"]),
               "--median", str(P["background"]["median_frames"]),
               "--skip-start", str(r["skip_start_s"]), "--skip-end", str(r["skip_end_s"])]
        print("background", run, ":", " ".join(cmd[2:])); subprocess.run(cmd, check=True)


def step_measure(runs, P, results, window):
    R_c, H_mm, grid = window
    out_csv = results / "spout_window.csv"
    rows = {r["run"]: r for r in csv.DictReader(open(out_csv))} if out_csv.exists() else {}
    for run, r in runs.items():
        bg = np.asarray(Image.open(r["bg"]).convert("L"), float)
        mask = np.asarray(Image.open(r["mask"]).convert("L")) > 127
        row, im = sg.measure_run(run, str(r["clip"]), bg, mask, r["px"], P, R_c, H_mm, grid)
        im.save(results / f"spout_window_{run}.png")
        rows[run] = row
        used = [s for s in "LR" if row[f"side_used_{s}"]]
        print(f"measure {run}: roll {row['roll_deg']} deg, bed surface row {row['bed_surface_row']} "
              f"(wall contact {'+'.join(used) or 'NONE'}), front {row['front_minus_side_mm']} mm lower"
              + ("" if used else "  <-- no wall contact: check the overlay"))
    fields = list(dict.fromkeys(k for r in rows.values() for k in r))
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields); w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])
    return {r["run"]: r for r in csv.DictReader(open(out_csv))}


def step_masks(runs, P, wrows):
    for run, r in runs.items():
        if run not in wrows or wrows[run]["bed_surface_row"] in ("", "nan"):
            print(f"masks {run}: no bed surface in spout_window.csv, skipped"); continue
        bg = np.asarray(Image.open(r["bg"]).convert("L"), float)
        mask = np.asarray(Image.open(r["mask"]).convert("L")) > 127
        masked, im, info = sg.cone_mask(bg, mask, r["px"], wrows[run], P)
        Image.fromarray((masked * 255).astype(np.uint8)).save(r["cone"])
        im.save(r["dir"] / f"mask_{run}_cone_check.png")
        print(f"masks {run}: band {info['band_px']} px ({info['band_mm']:.1f} mm; measured "
              f"{info['band_measured_px']}), open {info['open_before']:.3f} -> {info['open_after']:.3f}"
              + ("" if info["separated"] else "  <-- band does not separate column and cone: check"))


def frames_dir(run, r, cone):
    return r["dir"] / (f"{run}_out_cone" if cone else f"{run}_out")


def step_frames(runs, P, cone, force):
    for run, r in runs.items():
        out = frames_dir(run, r, cone)
        if (out / "pairs.csv").exists() and not force:
            print(f"frames {run}: {out.name} exists"); continue
        mask = r["cone"] if cone else r["mask"]
        if not mask.exists():
            sys.exit(f"frames {run}: {mask} missing (run the masks step)")
        cmd = [sys.executable, str(HERE / "piv_prep.py"), "subtract", str(r["clip"]), str(r["bg"]), str(out),
               "--balls", P["subtract"]["balls"], "--mask", str(mask), "--pairs",
               "--skip-start", str(r["skip_start_s"]), "--skip-end", str(r["skip_end_s"])]
        print("frames", run, "->", out); subprocess.run(cmd, check=True)


def step_config(sess, runs, sel, cone, results):
    rows = []
    for run, r in runs.items():
        fr = frames_dir(run, r, cone)
        rows.append(dict(run=run, window="S", frames_folder=str(fr),
                         mask_file=str(r["cone"] if cone else r["mask"]), dt_file=str(fr / "pairs.csv"),
                         px_per_mm=f"{r['px']:.3f}", roi_xywh="",
                         notes=(r.get("notes", "") + ("; " if r.get("notes") else "") +
                                ("cone open, interface band masked" if cone else "column mask"))))
        if not (fr / "pairs.csv").exists():
            print(f"config: warning, {fr / 'pairs.csv'} missing (run the frames step)")
    Wd = sess.get("wall") or {}
    for run, r in (Wd.get("runs") or {}).items():
        if sel and run not in sel:
            continue
        fr = resolve(r["frames"], Wd.get("raw_root", "~"))
        if not (fr / "timestamps.csv").exists():
            print(f"config: warning, {fr / 'timestamps.csv'} missing")
        rows.append(dict(run=run, window="W", frames_folder=str(fr), mask_file="",
                         dt_file=str(fr / "timestamps.csv"), px_per_mm=f"{float(r['px_per_mm']):.3f}",
                         roi_xywh=r["roi_xywh"], notes=r.get("notes", "")))
    path = results / "piv_config.csv"
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"config: {len(rows)} runs -> {path}")
    return path, [r["run"] for r in rows]


def archive(results, runs):
    dest = results / "archive" / _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    moved = []
    for run in runs:
        for f in sorted(results.glob(f"{run}_*")):
            if f.name.startswith(f"{run}_piv.mat") or f.name in (f"{run}_mean.png", f"{run}_sum.png") \
                    or f.name.startswith(f"{run}_window"):
                dest.mkdir(parents=True, exist_ok=True)
                shutil.move(str(f), dest / f.name); moved.append(f.name)
    print(f"archive: moved {len(moved)} files to {dest}" if moved else "archive: nothing to move")


# ---- main -----------------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("session", help="params/piv_sessions/<session>.yaml")
    ap.add_argument("--runs", nargs="*", default=None, help="only these runs (S and/or W)")
    ap.add_argument("--steps", default=",".join(STEPS), help=f"comma-separated, from {STEPS}")
    ap.add_argument("--results", help="results folder (default: the session's results_dir)")
    ap.add_argument("--no-cone", action="store_true", help="use the hand-drawn column masks as they are")
    ap.add_argument("--archive", action="store_true", help="move the runs' earlier results aside")
    ap.add_argument("--force", action="store_true", help="redo backgrounds and frames that exist")
    ap.add_argument("--settings", default=str(REPO / "params" / "piv_experiment.yaml"))
    a = ap.parse_args(argv)

    sess = yaml.safe_load(open(a.session))
    P = yaml.safe_load(open(a.settings))
    steps = [s.strip() for s in a.steps.split(",") if s.strip()]
    bad = [s for s in steps if s not in STEPS]
    if bad:
        sys.exit(f"unknown steps {bad}; choose from {STEPS}")
    cone = P["cone_mask"]["enabled"] and not a.no_cone
    results = resolve(a.results or sess["results_dir"], REPO)
    results.mkdir(parents=True, exist_ok=True)
    sel = set(a.runs) if a.runs else None
    runs = spout_runs(sess.get("spout") or {}, sel)
    for run, r in runs.items():
        for k in ("clip", "mask"):
            if not r[k].exists():
                sys.exit(f"{run}: {k} {r[k]} not found")
    print(f"session {sess['session']}: {len(runs)} spout runs, cone {'open' if cone else 'masked'}, results {results}")

    window = rig_window()
    if a.archive:
        archive(results, list(runs) + [w for w in ((sess.get('wall') or {}).get('runs') or {}) if not sel or w in sel])
    if "background" in steps:
        step_background(runs, P, a.force)
    wrows = {}
    if "measure" in steps:
        wrows = step_measure(runs, P, results, window)
    elif (results / "spout_window.csv").exists():
        wrows = {r["run"]: r for r in csv.DictReader(open(results / "spout_window.csv"))}
    if "masks" in steps and cone:
        step_masks(runs, P, wrows)
    if "frames" in steps:
        step_frames(runs, P, cone, a.force)
    if "config" in steps:
        cfg, cfg_runs = step_config(sess, runs, sel, cone, results)
        done = [r for r in cfg_runs if (results / f"{r}_piv.mat").exists()]
        sel_txt = "[]" if not sel else "[" + " ".join(f'"{r}"' for r in sorted(cfg_runs)) + "]"
        print("\nIn MATLAB:")
        print(f"  cd('{REPO / 'src' / 'experiment' / 'matlab'}')")
        print(f"  run_piv_all({sel_txt}, 'Config', \"{cfg}\", 'OutDir', \"{results}\")")
        if done:
            print(f"  (already done, will be skipped: {', '.join(done)}; rerun this with --archive to redo them)")


if __name__ == "__main__":
    main()
