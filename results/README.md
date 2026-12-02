# Results record — Case V / Case D runs (branch `case-v-d-day10-13`)

Written 2026-12-02, when the raw MFiX output under `cases/` (14.3 GB, 1,768
files) was deleted from this checkout to free disk space. This file records
what each run showed, what was kept, and how to get the raw output back.

Nothing here is a validated result. The headline finding of this branch is that
the Case V model does **not** yet reproduce the published centerline gas
velocity; see "What the runs showed".

## What was kept

| Path | Content |
|---|---|
| `results/run_log.csv` | One row per run and per AWS Batch submission, with parameters, status and findings. The authoritative record. |
| `results/fig_d*.png`, `fig_d*.csv`, `fig_audit_centerline_vs_s1.*` | Figures and their data, as before. |
| `results/run-archive/inventory.csv` | Every deleted run folder: file count, bytes, dates, S3 prefix, and how many local files matched S3 by name and size. |
| `results/run-archive/V_3d/…`, `D_sweep13_smoke/…` | The small monitor CSVs (`*_P_INLET.csv`, `*_P_TOP_BED.csv`, `*_CENTERLINE_VG.csv`) and `run.log` from each run folder, at the same relative path they had under `cases/`. |
| `results/run-archive/D_sweep13/case_00`–`case_03` | Monitor CSVs and `run.log` for the four sweep cases that ran, fetched from S3 (they were never pulled before). |
| `cases/**` inputs | Decks (`*.mfx`), `manifest.json`, `run.sh`, templates. Untouched. |
| `notes/day10_summary.md`, `day11_summary.md`, `day13_summary.md` and the `day10_*` reviews | The narrative of each fix. |

Twenty small monitor/log files from local smoke runs were offloaded to iCloud
and could not be read, so they were not archived (list at the end).

## What the runs showed

Case V is the ORNL/UTK cold mockup spouted bed (0.05 m column, 60° cone, 4 mm
inlet, 54.5 g of 500 µm ZrO₂ in air, U_in = 30 m/s). The validation target is
the centerline gas velocity in S1 Fig. 1 (Pannala et al. 2006).

### Centerline gas velocity against S1 Fig. 1

From `results/fig_audit_centerline_vs_s1.csv`, m/s at height z above the inlet:

| Run | Window | 12.8 mm | 17.3 | 21.8 | 25.8 | 30.3 | 34.9 | 40.9 |
|---|---|---|---|---|---|---|---|---|
| S1 experiment | — | 26.64 | 22.32 | 19.11 | 13.07 | 7.26 | 3.84 | 1.90 |
| ORNL TFM (S1) | — | 21.52 | 15.15 | 10.26 | 8.11 | 6.15 | 3.76 | 1.74 |
| Day-10 R3 PIC (2 mm mesh) | 1.0–7.0 s | 3.11 | 2.59 | 2.13 | 1.74 | 0.97 | 0.35 | 0.13 |
| Day-11 CGP-DEM | 1.0–2.6 s | 2.55 | 1.73 | 1.70 | 1.92 | 1.03 | 0.29 | −0.02 |
| Day-10 R5d PIC (1 mm, dt_max 5e-5) | 0.33–0.50 s | 14.98 | 10.72 | 6.75 | 4.40 | 2.31 | 1.05 | 0.29 |

The best run (R5d) reaches 0.15–0.56 of the measured velocity over a 0.17 s
window that includes the start-up eruption. That is a fail against the
measurement. No run gave a usable pressure spectrum (windows too short or the
bed not spouting).

### Day 10 — MP-PIC (`cases/V_3d/day10*`)

| Run | Where | Outcome |
|---|---|---|
| R1 (2 mm NETL-clone geometry) | AWS | No spout: zero fluid cells in the stub tube (cut-cell classifier blocks a 2 mm orifice on a 2 mm mesh). |
| `day10_r2_smoke`, `day10_r2_taper_smoke` | local, 0.03 s | Wider stub restores inflow (stub velocity 7.5 m/s, jet 12–51 m/s above the orifice). |
| R3 "Fix A" (4-quadrant initial condition) | AWS, 7 s | Clean numerics, but the jet dies by about 15 mm: 2.4 m/s at mid-bed against about 15 m/s, no fountain. |
| `day10_r3_smoke`, `day10_r4_smoke` | local | Deck checks for R3 and R4. |
| R4 (1 mm mesh, straight 4 mm stub) | AWS, 48 h wall | Reached only t = 0.521 s of 5 s. Mean ΔP −905 Pa against a −900 Pa hydrostatic target; mid-bed centerline 5.8 ± 1.7 m/s. Too short for a spectrum. |
| `day10_r5_smoke` (membrane-free STL) | local, 0.08 s | Removes the dt collapse, but the bed slumps into the orifice at 30–50 ms (ΔP +23–26 kPa). |
| `day10_r5b_smoke` (loose initial bed) | local, 0.1 s | Delays the seal but does not prevent it (ΔP +11–15 kPa, no recovery). |
| `day10_r5c_smoke` | local | Stopped at t = 0.0076 s to run on AWS instead; no data. |
| `day10_r5c` (no gas column, inlet ramp) | AWS, 0.3 s | Numerically healthy, physically an internal spout: jet cavity to about 16 mm, bed static above 24 mm. dt sat at the 1e-3 cap (CFL about 30 in the jet). |
| `day10_r5d` (restart of R5c, dt_max 5e-5) | AWS, to 0.5 s | Jet now penetrates and a fountain erupts at t ≈ 0.38–0.50 s. Centerline row above. |

### Day 11 — CFD-DEM (`cases/V_3d/day11*`)

- The stored `day11` run is the 1 mm-mesh, coarse-grain ×5 deck (60 × 220 × 60
  cells, 20,824 parcels, job `4429b74d`). It hit the 48 h Batch wall limit at
  t = 2.622 s of 5 s.
- Residence times over 1.0–2.6 s (`fig_d11_V_3d_dem_residence.csv`): spout
  0.110 ± 0.084 s (6,779 parcels), fountain 0.087 ± 0.044 s (10,622 parcels),
  sampled every 0.05 s.
- Centerline velocity is 2–3 m/s against 13–27 m/s measured (table above).
- The earlier decks seeded only 36.7 g of the 54.5 g inventory; the `run.log`
  of the stored run still reports unsuccessful seeding in one region.
- `day11_smoke*`, `day11_r3*_smoke`, `day11_r4_smoke` are local deck checks of
  0.03–0.1 s.

### Day 13 — Case D sweep (`cases/D_sweep13*`)

- Twelve one-at-a-time cases were prepared (flow, gas, particle density, drag
  model, restitution). The local folders only ever held inputs.
- Four cases ran on AWS to t = 5.5 s and are in S3: `case_00` (baseline),
  `case_01`–`case_03` (U/U_ms = 1.1, 1.3, 1.5). Cases 04–11 have no results.
- These used the 2 mm mesh that R4 later showed cannot resolve the inlet jet,
  so they are not design results. For the record, averaged over t ≥ 1 s from
  the archived monitors:

  | Case | U_in (m/s) | Mean ΔP top−inlet (Pa) | ΔP std (Pa) | Centerline v_g monitor (m/s) |
  |---|---|---|---|---|
  | 00 | 30.0 | −472 | 864 | 6.09 |
  | 01 | 17.5 | −704 | 455 | 1.63 |
  | 02 | 20.7 | −639 | 658 | 3.41 |
  | 03 | 23.9 | −871 | 984 | 3.85 |

- `D_sweep13_smoke` (cases 06–09, 0.1 s, local) passed the deck checks for the
  hot-argon, argon/hydrogen, UO₂ and Gidaspow variants.
  `D_sweep13_smoke_case00` is a single-frame local check.

## Known inconsistencies

- `fig_audit_centerline_vs_s1.csv` labels the Day-11 row "pre-R4", but the
  deck stored with that run in S3 is the 1 mm (R4) mesh.
- `notes/day13_summary.md` says the sweep was not submitted; `run_log.csv`
  records two submissions and S3 holds four finished cases.
- The S3 prefix `results/day10/` was reused by every Day-10 submission up to
  R4. It now holds R4's files (frames 0–10, uploaded 2026-10-13) mixed with
  R3's frames 11–140 (uploaded 2026-10-10). Check the upload date of each
  object before treating the folder as one run.

## Getting the raw output back

The AWS Batch jobs wrote their output to S3, and it is still there (checked
2026-12-02; the bucket has no lifecycle rule, so nothing expires).

| Run | S3 prefix | Objects | Size |
|---|---|---|---|
| Day-10 R3/R4 mix | `s3://triso-cfd-mfix/results/day10/` | 433 | 2.0 GB |
| Day-10 R5c | `s3://triso-cfd-mfix/results/day10_r5c/` | 95 | 1.5 GB |
| Day-10 R5d | `s3://triso-cfd-mfix/results/day10_r5d/` | 73 | 1.2 GB |
| Day-11 DEM | `s3://triso-cfd-mfix/results/day11/` | 139 | 2.7 GB |
| Case D sweep | `s3://triso-cfd-mfix/sweep/D_sweep13/results/case_00/` … `case_03/` | 255 each | 0.9 GB each |

The inputs each job ran are at `s3://triso-cfd-mfix/cases/<run>/` and
`s3://triso-cfd-mfix/sweep/D_sweep13/case_NN/`.

### Instructions for an agent

1. Check access: `aws sts get-caller-identity` (account 913447902276, region
   `us-east-1`). If it fails, ask the user to log in; do not guess credentials.
2. Look before pulling: `aws s3 ls s3://triso-cfd-mfix/results/<run>/ --summarize --human-readable`.
3. Pull only what the question needs. The monitors and logs are a few hundred
   kB; the `.vtu`/`.vtp` frames are the bulk.

   ```bash
   # monitors and logs only
   aws s3 sync s3://triso-cfd-mfix/results/day11/ cases/V_3d/day11/ \
       --exclude '*' --include '*.csv' --include 'run.log' --include '*.LOG'

   # everything, into the layout the post-processors expect
   aws s3 sync s3://triso-cfd-mfix/results/day11/      cases/V_3d/day11/
   aws s3 sync s3://triso-cfd-mfix/results/day10_r5c/  cases/V_3d/day10_r5c/aws_out/
   aws s3 sync s3://triso-cfd-mfix/results/day10_r5d/  cases/V_3d/day10_r5d/aws_out/
   aws s3 sync s3://triso-cfd-mfix/results/day10/      cases/V_3d/day10/aws_out/
   aws s3 sync s3://triso-cfd-mfix/sweep/D_sweep13/results/case_00/ cases/D_sweep13/case_00/
   ```

4. Pull to a disk with room, and not into an iCloud-synced folder: offloaded
   files there stall every read.
5. The pulled files are gitignored (`.gitignore`, `cases/**`); do not commit
   them. Delete them again when the reassessment is done.
6. Re-run the post-processing with the modules in `src/post/`
   (`plot_V_3d_day10`, `plot_V_3d_day11`, `plot_V_3d_day13`) and the checker in
   `.claude/skills/mfix-smoke-validate/check_smoke.py`.
7. The Batch job records themselves have expired from the Batch API; the job
   ids in `run_log.csv` are for reference only. The helper scripts
   `src/aws/submit.py` and `src/aws/poll.py` are not on this branch (they live
   on `main`); `notes/aws_batch.md` describes the stack.

### What cannot be pulled back

These existed only on this Mac and are gone. All can be regenerated from the
committed decks and drivers.

- Every local smoke run: `V_3d/day10_r2_smoke`, `day10_r2_taper_smoke`,
  `day10_r3_smoke`, `day10_r4_smoke`, `day10_r5_smoke`, `day10_r5b_smoke`,
  `day10_r5c_smoke`, `day11_smoke`, `day11_smoke_pre_fix`, `day11_r3_smoke`,
  `day11_r3b_smoke`, `day11_r3c_smoke`, `day11_r4_smoke`, `D_sweep13_smoke`,
  `D_sweep13_smoke_case00` (about 4.8 GB in total). Their findings are in
  `run_log.csv`; re-run with `src/run_V_3d_day10.py`, `run_V_3d_day11.py` or
  `run_V_3d_day13.py` in the `triso-cfd/mfix:26.1.2` image.
- 34 leftover files of the Day-10 R3 run in `day10/aws_out` (restart and
  `.SP*` files and particle frames 0–10) that R4 overwrote in S3. R3's frames
  11–140 are still in S3.
- An earlier, partial pull of `day10_r5d`; S3 holds the complete run.
- The generated geometry files `geometry_0001.stl` (80 MB per case folder);
  `src/make_stl.py` rebuilds them.

Monitor/log files not archived because iCloud would not deliver them:

```
D_sweep13_smoke/case_08/V_3D_P_INLET.csv
D_sweep13_smoke_case00/run.log
V_3d/day10/aws_out/aws_out/V_3D_P_INLET.csv
V_3d/day10/aws_out/aws_out/V_3D_P_TOP_BED.csv
V_3d/day10_r2_smoke/V_3D_CENTERLINE_VG.csv
V_3d/day10_r2_smoke/V_3D_P_INLET.csv
V_3d/day10_r2_smoke/V_3D_P_TOP_BED.csv
V_3d/day10_r2_taper_smoke/V_3D_CENTERLINE_VG.csv
V_3d/day10_r4_smoke/run.log
V_3d/day10_r5_smoke/run.log
V_3d/day10_r5b_smoke/run.log
V_3d/day10_r5c_smoke/V_3D_CENTERLINE_VG.csv
V_3d/day10_r5c_smoke/V_3D_P_TOP_BED.csv
V_3d/day10_r5c_smoke/run.log
V_3d/day11_r3b_smoke/V_3D_DEM_CENTERLINE_VG.csv
V_3d/day11_r3b_smoke/V_3D_DEM_P_INLET.csv
V_3d/day11_r3b_smoke/V_3D_DEM_P_TOP_BED.csv
V_3d/day11_r4_smoke/V_3D_DEM_CENTERLINE_VG.csv
V_3d/day11_smoke/run.log
V_3d/day11_smoke_pre_fix/V_3D_DEM_CENTERLINE_VG.csv
```
