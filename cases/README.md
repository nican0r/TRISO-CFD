# Run folders and raw output (branch `main`)

Written 2026-12-02, when the raw MFiX output under `cases/` (34.9 GB, 19,850
files) was deleted from this checkout to free disk space. The input decks stay
here. This file says what each group of runs showed, what was kept, and how to
pull the raw output back from S3.

**No C26 case is validated.** The results and their interpretation are in
[implementation-steps/08-results.md](../implementation-steps/08-results.md) and
[09-findings-and-open-items.md](../implementation-steps/09-findings-and-open-items.md);
this file does not replace them.

## What is where now

| Path | Content | In git |
|---|---|---|
| `cases/C26_3d/<run>/` | Deck (`*.mfx`), `gridmap.dat`, `manifest.json`, `run.sh` for the primary sweeps, the drag-closure screen and the earlier inlet layouts | yes |
| `cases/run-inventory.tsv` | Every C26 run folder that held output on 2026-12-02: file count, bytes, dates, S3 prefix, and how many local files matched S3 by name and size. It still lists the smoke and timing folders removed on 2026-12-06 | yes |
| `results/run_log.csv` | One row per run and per Batch submission, with scores and findings | yes |
| `results/*_apex_v232*`, `*_fullface_*nointerp_v232*`, `c26_pivlab_rerun*` | Primary-sweep scores, maps and figures | yes |
| other `results/c26_*.csv`, `fig_*.png` | Scores and comparison tables for the non-primary runs | no (local, `.gitignore` "primary results only") |
| `results/run-archive/<group>/<run>/` | Per-run monitor CSVs and the scoring products that were in `aws_out/post/` (`score.json`, `health.log`, `piv.log`, `split.log`, `step3.log`), 415 files, 14 MB | no (local) |

Eighty small files were offloaded to iCloud and could not be read: 71 scoring
products in `aws_out/post/` and 9 smoke-run monitor CSVs. They were left in
place in their run folders, not deleted.

## What the runs showed

All C26 runs model the Conry et al. 2026 spouted bed with coarse-grained DEM
on MFiX 23.2. Windows are t = 2.4–3.0 s for 3 s runs unless stated.

### Primary sweeps (c01–c09, 3 s each)

| Sweep | Suffix | Outcome |
|---|---|---|
| Single-cell bore inlet | `_fullface_bore_mom_nointerp_v232` | Maps have C26's shape but run 1.3–1.4× C26's model speed; no c01–c03 map matches. Wall velocity 0.64–1.06× C26's model. Fountain 2.5–3× the experiment's height. |
| 2 × 2 control inlet | `_apex_v232` | No match either; c02 scores 0.778 / 0.825 / 0.0048 (CC / SSI / MSE). Wall velocity 3.0–6.3× C26's model. Spout closes about a third of the time. |

Coated beds (c05–c07) do not spout at 12 slpm with either inlet. Full tables
are in file 08.

### Drag-closure screen on the bore inlet (2026-11-01 to 11-03)

0.5 s smokes of c02 against the production closure (TGS: fountain 75.9 mm,
spout gas share at 30 mm 0.78), window 0.30–0.50 s:

| Run suffix | Fountain (mm) | Gas share at 30 mm | Pre-registered verdict |
|---|---|---|---|
| `_gidaspow_smoke05` | 22.7 | 0.23 | inconclusive |
| `_bvk_smoke05` | 23.8 | 0.21 | inconclusive |
| `_wenyu_smoke05` | 24.6 | 0.29 | inconclusive |
| `_kochhill_smoke05` | 20.1 | 0.30 | supports |
| `_tpkkv_smoke05` | 32.1 | 0.29 | inconclusive |
| `_tgs_clip050_smoke05` | 42.3 (rising) | 0.27 | inconclusive |
| `_difelice_smoke05` | none | 0.00 | inconclusive; jet stops inside the bed |
| `_syamobrien_smoke05` | none | 0.00 | inconclusive; jet stops inside the bed |

`c02_…_tgs_clip050_1s` (1 s): fountain oscillates at 38–47 mm with no trend,
inside C26's own model band.

3 s runs at 10 / 12 / 14 slpm (c01 / c02 / c03), fountain 99th percentile and
PIVlab map verdict:

| Closure | c01 | c02 | c03 |
|---|---|---|---|
| BVK (`_bvk_v232`) | no spout (1.3 mm) | 12.2 mm, below the experiment's 24–29; no match | 38.6 mm, inside the experiment band; no match (CC, MSE) |
| TGS with 0.50 gas-fraction floor (`_tgs_clip050_v232`) | no fountain (1.8 mm), internal jet | 39.0 mm, above the experiment, inside C26's model band; no match on the headline | 82.2 mm, above both bands; no match |

Neither closure matches at all three flows. The numbers come from
`results/run_log.csv` rows dated 2026-11-02 and 2026-11-03.

### Earlier inlet layouts (2026-10-19 to 10-27)

`_massonly`, `_massonly_axisface`, `_momentum24` (c01–c09 each),
`c02_momentum24_nointerp`, `c02_point_v232`, `c02_point_mom_v232`,
`c02_apex_mom_v232`, plain `c01`, and the smokes the acceptance criteria name.
These are the layouts that
led to the two primary inlets; none matched C26. Why each was dropped is in
[file 04](../implementation-steps/04-gas-inlet-layouts.md) and the "Dead ends"
list in file 09. Per-run numbers are in `results/run_log.csv`; the comparison
tables `results/c26_compare_*.csv` are local only. Their raw output had already
been removed from this checkout; it is in S3.

### Run folders removed on 2026-12-06

The repository was reduced to the C26 work on 2026-12-06. These run folders
were removed from the branch; their decks are at tag `archive/pre-cleanup`.

- C26 smoke, timing and check runs that nothing else cites: `c01_smoke`,
  `c01_smoke_r2`, `c01_smoke_r5_dpvm_noclip`, `c01_smoke_r5_noclip`,
  `c01_smoke_r6_clip030`, `c01_massonly_axisface_smoke`, `c02_smoke`,
  `c04_massonly_smoke`, `c07_smoke`, `c07_massonly_smoke`, `c07_q18_smoke`,
  `c09_smoke`, `c01_stl_h_timing`, `c01_stl_q_timing`, `c01_gridmap_check`,
  `c01_aws4_timing`, `c01_aws9_timing`, `c02_apex_dry`. Their findings are in
  `run_log.csv`. The smokes that `params/c26_acceptance.yaml` or a parameter's
  source comment names were kept.
- Pre-C26 runs: `fb_sweep/` (the 2D flat-bottom fluidization sweep of
  2026-10-03), `V_2d/day9` (the 2D Case V smoke of 2026-10-07), `V_3d/` and
  `tut_tfm2d/`. Their run-log rows were removed with them.

## Getting the raw output back

Every AWS Batch job wrote to `s3://triso-cfd-mfix/results/<run>/`, where
`<run>` is the run folder name. Checked 2026-12-02: all prefixes below exist,
every local file that was deleted from an S3-backed run matched its S3 object
by name and size, and the bucket has no lifecycle rule, so nothing expires.

| Group in S3 | Runs | Size |
|---|---|---|
| `c0X_fullface_bore_mom_nointerp_v232` | c01–c09 | 7.7 GB |
| `c0X_apex_v232` | c01–c09 | 7.4 GB |
| `c0X_fullface_bore_mom_nointerp_bvk_v232`, `…_tgs_clip050_v232` | c01–c03 each | 2.9 GB each |
| `c02_fullface_bore_mom_nointerp_<closure>_smoke05` (8 closures), `c02_fullface_bore_mom_v232_smoke05` | c02 | 0.8 GB each |
| `c02_fullface_bore_mom_nointerp_tgs_clip050_1s` | c02 | 1.2 GB |
| `c0X_massonly`, `c0X_massonly_axisface`, `c0X_momentum24` | c01–c09 each | 7.2, 7.1, 6.9 GB |
| `c02_momentum24_nointerp`, `c02_point_v232`, `c02_point_mom_v232`, `c02_apex_mom_v232`, `c01` | one run each | 0.9 GB each |
| smokes and timing: `c01_smoke`, `c01_smoke_r2`, `c01_gridmap_check`, `c01_aws4_timing`, `c01_aws9_timing`, `c02_apex_smoke03`, `c02_momentum24_nointerp_smoke03`, `c02_point_v232_smoke05`, `c02_point_mom_v232_smoke05` | one run each | 0.1–0.8 GB each |

All C26 runs together are 59 GB in S3. The same bucket holds the Case V/D runs
(`results/day10*`, `day11`, `sweep/D_sweep13/`, documented at tag
`archive/case-v-d-day10-13` in `results/README.md`) and the PIV-rig runs
(`results/a1`…`w2`, branch `piv-rig-model`).

### Instructions for an agent

1. Check access: `aws sts get-caller-identity` (account 913447902276, region
   `us-east-1`). Credentials come from `aws login`; if the call fails, ask the
   user to log in. The project's `src/aws/*.py` shell out to the AWS CLI for
   the same reason.
2. Find the run: its name is the folder under `cases/C26_3d/` and the `case`
   column of `results/run_log.csv`. Confirm it is there and how big it is:

   ```bash
   aws s3 ls s3://triso-cfd-mfix/results/<run>/ --summarize --human-readable | tail -2
   ```

3. Pull only what the question needs. Scores can usually be recomputed from the
   particle frames alone.

   ```bash
   # monitors and logs only (a few MB)
   aws s3 sync s3://triso-cfd-mfix/results/<run>/ cases/C26_3d/<run>/aws_out/ \
       --exclude '*' --include '*.csv' --include 'run.log' --include '*.LOG' --include 'manifest.json'

   # particle frames, no gas fields (about two thirds of a run)
   aws s3 sync s3://triso-cfd-mfix/results/<run>/ cases/C26_3d/<run>/aws_out/ --exclude 'BACKGROUND_*'

   # everything (0.6–1.2 GB per 3 s run)
   aws s3 sync s3://triso-cfd-mfix/results/<run>/ cases/C26_3d/<run>/aws_out/
   ```

   `cases/<group>/<run>/aws_out/` is the layout the scoring scripts expect, and
   it is gitignored.
4. Pull to a disk with room, and not into an iCloud-synced folder: offloaded
   files there stall every read, including `git status`.
5. Re-score as in
   [implementation-steps/06-running-a-case.md](../implementation-steps/06-running-a-case.md)
   and [07-measurement-and-scoring.md](../implementation-steps/07-measurement-and-scoring.md)
   (`src/post/c26/`, `src/post/piv_c26_export_frames.py`). Acceptance criteria
   are in `params/c26_acceptance.yaml`; do not change them after seeing a result.
6. Do not commit the pulled files, and delete them when the reassessment is
   done.
7. Batch job ids in `run_log.csv` are for reference; job records older than
   about a week are no longer returned by `aws batch describe-jobs`.

### What cannot be pulled back

The local smoke, timing, `fb_sweep` and `V_2d/day9` runs listed above never
went to S3 (about 4.6 GB). Their output is gone; re-run them from the decks
at tag `archive/pre-cleanup` if needed. The generated
`geometry_0001.stl` in each run folder is rebuilt by `src/make_stl.py` and is
also in S3 under `cases/<run>/`.
