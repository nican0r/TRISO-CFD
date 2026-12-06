# Experiment PIV pipeline (spouted-bed rig)

From the raw videos of a session to velocity maps on the simulation's spout-map window.

| File | What it does |
|---|---|
| `piv_session.py` | the one command: backgrounds, axis and bed surface, cone masks, frame pairs, MATLAB config |
| `spout_geometry.py` | column axis, bed surface, comparison window and cone mask for one window S run |
| `piv_prep.py` | background median and background-subtracted, masked 4.17 ms frame pairs (unchanged from `~/piv_runs`) |
| `matlab/run_piv_all.m` | PIVlab PIV of every run in the config, then `make_piv_maps` |
| `matlab/make_piv_maps.m` | maps (C26 definitions, gap handling as the simulation), window maps, summary |
| `../../params/piv_experiment.yaml` | pipeline settings (lengths in mm, so they hold after moving or zooming the camera) |
| `../../params/piv_sessions/<session>.yaml` | one file per session: clips, hand-drawn column masks, scales, wall-run folders (`TEMPLATE.yaml`) |

Python runs in the project venv (`.venv/bin/python`); it needs numpy, Pillow, PyYAML, scipy (all
pinned in `requirements.txt`) and `ffmpeg`/`ffprobe` and `git` on the PATH. MATLAB needs
R2019b+, the Image Processing Toolbox and PIVlab on the path (PIVlab only for `run_piv_all`).

## A new session

1. Record. Copy `params/piv_sessions/TEMPLATE.yaml` to `params/piv_sessions/<date>.yaml` and fill it in.
2. For each window S run, draw the column mask (paint, then `piv_prep.py mask`): white = masked, with
   the bottom edge along the top of the cone-column interface band (the glass lip).
3. From the repo root:

   ```bash
   .venv/bin/python src/experiment/piv_session.py params/piv_sessions/<date>.yaml
   ```

   It makes the backgrounds, measures each run's axis and bed surface, builds the cone masks and the
   frame pairs, writes `piv_config.csv` in the results folder and prints the MATLAB call.
4. Check the overlays before the PIV: `spout_window_<run>.png` in the results folder (blue axis,
   green surface line, magenta wall contact used, white window) and `mask_<run>_cone_check.png`
   next to each mask (red masked, yellow interface band). Fix settings and rerun with
   `--steps measure,masks` (add `frames --force` if a mask changed).
5. In MATLAB, paste the printed `run_piv_all(...)` call. It runs the PIV and then `make_piv_maps`.

Useful options: `--runs IS02_S IS02_W` (only these), `--steps measure,masks` (only these steps),
`--results <folder>` (another results folder, e.g. for a test), `--no-cone` (use the column masks
as drawn), `--archive` (move earlier results of the selected runs aside so they are redone),
`--force` (redo backgrounds and frames that exist).

## What depends on the camera setup

Every frame position comes from the run's own column mask (the lip is its bottom edge) and the
cone silhouette, so moving or zooming the camera is fine. Check after a setup change:

- `cone_mask.band_min_mm` (4.6 mm): set for the 2026-11-05 view from above, where the lip band is
  seen as a broad ellipse. A level camera at rim height sees it nearly edge-on; lower it after
  checking `mask_<run>_cone_check.png`.
- `spout_window.dark` (110): the background beside the cone silhouette must be darker than this.
- `spout_window.cone_scan_half_width` (0.7): the cone edges are searched within this fraction of
  the column width either side of the center; keep other dark/bright edges (tubing) outside it.

## Outputs (results folder)

`<run>_piv.mat` (vectors and maps), `<run>_mean.png`, `<run>_sum.png`, `<run>_window_mean.csv`,
`<run>_window_sum.csv`, `<run>_window.png`, `spout_window.csv`, `spout_window_<run>.png`,
`piv_summary.csv`, `piv_config.csv`. Map definitions are in the header of `make_piv_maps.m`.
