# 10. PIV rig model: changes from the C26 model

Branch `piv-rig-model`. This adapts the C26 model to the benchtop rig built
to replicate the C26 experiment, using the measurements in `data/piv_rig/`
(IDs such as T1 and N1 below are rows of its Apparatus sheet, measured
2026-11-02).

**Status: r01, r02, r03 and the 20 slpm step-down were submitted to AWS on
2026-11-05. r03 failed at t = 0.13 s (see "r03 failure") and was resubmitted the
same day from its t = 0.12 s state with a larger pressure-solve sweep limit, as
`r03_leq200`. On 2026-11-06 r01 and r02 finished their 3 s and both scored
`SPOUTS`, r01 only marginally (see "3 s results"). The step-down scored
`in_between`, so it does not yet decide the drag question (see "Step-down
result"). Also on 2026-11-06 the flows turned out
to be air-scale rotameter readings, so r01–r03 ran 5.5–6.7 % below the rig's test
conditions; `q1`–`q3` hold the corrected flows and were submitted the same day
(see "Flow scale correction"). On 2026-11-07 `r03_leq200` and `q1`–`q3` were
scored: all four `SPOUTS`, health passed, no stalls under the raised sweep
limit (see "3 s results (q1–q3, r03_leq200)"). The model therefore spouts at
every flow the rig spouted at and loses the fountain below the measured limit,
but its fountain heights are large and grow steeply with flow; whether TGS is the
right closure now turns on the rig's fountain heights, which are not measured.
On 2026-11-08 the compressed-air cases `a1`–`a3` were added; the `a1` smoke
passed and the three 3 s runs were submitted (see "Compressed air variant");
they finished on 2026-11-09 and all three score `SPOUTS`, `a1` with a health
FAIL for one parcel left in the bore. On 2026-11-09 the model was
compared with the rig's own PIV for the first time (see "First comparison") and
`s1`–`s3`, the air cases with steel contact values, were built and dry-run (see
"Steel contact values") and submitted the same day. Between 2026-11-20 and
2026-12-01 the contact values were varied one at a time (`f1`–`f3`, `e1`–`e3`)
and wall adhesion and wall rolling friction were added (`w2`, `fw1`–`fw3`); on
2026-12-03 all of them were compared with the rig's 2026-11-15 PIV session.
`fw1`–`fw3` are the first runs whose wall layer falls inside the experiment's
range, and they are the closest set on the fountain at the two higher flows but
not at the lowest (see "Contact and wall parameters against the 2026-11-15
experiment"). Nothing here is validated against the experiment.**

The rig is added alongside C26, not in place of it. C26 decks and STLs still
render byte-identical (checked for three decks, including the production
single-cell deck's STL, md5 `59ddf7c1`).

```bash
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case all
# writes cases/PIV_rig_3d/r01, r02, r03; decks RIG_r0X.mfx
```

## Values that changed

| Quantity | C26 model | PIV rig | Source |
|---|---|---|---|
| Column ID | 50.4 mm | **51.0 mm** | T1 |
| Orifice / throat diameter | 2.38 mm | **2.70 mm** | N1 |
| Cone angle | 60° | **60° exact** (sheet: 2 × 29.8°) | your instruction |
| Wall below the rim | one 60° cone from the throat | **measured profile, table below** | N1, N2, F1, F12, F8, 60° |
| Cone top | r = 25.2 mm at y = 41.6 mm | **r = 27.5 mm at y = 47.76 mm** | F8, 60° |
| Rim pocket and step | none | **vertical wall to y = 50.0 mm, then a 2 mm downward step to the tube** | F8, F11, T1; your choice |
| Outlet height | 210 mm | **354.57 mm** (tube top 354.80 mm, nearest whole row) | F11 + T3 |
| Cells across column | 24 (2.1 mm) | **21 (2.4286 mm)** | your choice |
| Box | 25 × 104 × 25 | **23 × 150 × 23** (50,407 fluid cells; C26 42,520) | derived |
| Source face vs orifice | 4.41 vs 4.45 mm² (−1 %) | **5.90 vs 5.73 mm² (+3 %)** | derived |
| Gas | Ar, 25 °C, 1.633 kg/m³ | **N₂, 25 °C, 1.145 kg/m³, 1.80e-5 Pa·s** | your instruction |
| slpm reference | 25 °C, 1 atm, Ar | **25 °C, 1 atm, N₂** | your choice |
| Particle | YSZ, 411.6 µm, σ 12.2 µm | **steel, 822 µm, σ 10.3 µm** (±3σ) | Particles sheet |
| Density | 6000 kg/m³ | **7585 kg/m³** | Particles sheet |
| Statistical weight W | 10 | **1** (C26 Table 2 steel) | your choice |
| Parcels | 27,317 estimated | **27,188 estimated**; 27,028 seeded (59.64 g) | 27,200 × 2.2059 mg = 60 g |
| Packed fraction (H_static only) | 0.57 | **0.60**, giving H_static = 33.2 mm | implied by the sheet's 13,184 mm³ |

Mesh note: at a 2.7 mm orifice, 22 or more cells do not fit the bore because
the cone's apex (y = −2.338 mm) falls below the bore floor. So 24 cells could
not carry over; 21 keeps one cell face about equal to the orifice.

## The wall profile

| y (mm) | Wall | Set by |
|---|---|---|
| below 0 | one-cell square bore holding the source cell, as in the C26 single-cell inlet | dx |
| 0 to 11.79 | 60° recess line, from r = 1.35 mm to the glass radius, r = 8.155 mm | N1, 60°, F1 |
| 11.79 to 14.25 | vertical, r = 8.155 mm (the glass bore) | F1; plug top 10.65 + F12 |
| 14.25 to 47.76 | 60° glass cone, to r = 27.5 mm | F8, 60° |
| 47.76 to 50.00 | vertical, r = 27.5 mm (2.24 mm; the lip measures 2.26 mm) | F8, F11 |
| 50.00 | 2 mm flat step, facing down | F8, T1 |
| 50.00 to 354.57 | column, r = 25.5 mm, to the outlet | T1, F11 + T3 |

The stack closes against the measured rim height: 10.65 + 3.60 + 33.51 + 2.26
= 50.02 mm, against F11 = 50.00 mm. It only closes with the remeasured
F12 = 3.60 mm; the first reading of 1.50 mm left a 2.08 mm gap.

**The ledge left out.** At the plug top (y = 10.65 mm) the real wall has a flat,
upward-facing step 0.65 mm wide: 0.32 mm of plug wall top (N2 to N3), then the
0.33 mm clearance gap between plug and glass (N3 to F1). The model instead
continues the recess line up to the glass radius. That changes the bed volume
by 0.14 %, is about a quarter of a cell, and avoids a flat surface for parcels
to rest on, which slowed an earlier bore design badly enough to retire it.

## Cases

The inlet layout is unchanged: one walled source cell on the axis in the bore
row y ∈ [−dx, 0], with momentum, and gas leaving only through the top face.

| Case | Flow | ṁ | Orifice velocity | `ps_v_g` = Q/dx² |
|---|---|---|---|---|
| r01 | 24 slpm | 4.580e-4 kg/s | 69.9 m/s | 67.8 m/s |
| r02 | 26.5 slpm | 5.057e-4 kg/s | 77.1 m/s | 74.9 m/s |
| r03 | 30 slpm | 5.725e-4 kg/s | 87.3 m/s | 84.8 m/s |
| q1 | 25.40 slpm | 4.847e-4 kg/s | 73.9 m/s | 71.8 m/s |
| q2 | 28.19 slpm | 5.380e-4 kg/s | 82.1 m/s | 79.7 m/s |
| q3 | 32.16 slpm | 6.137e-4 kg/s | 93.6 m/s | 90.9 m/s |

All cases use 60 g. q1–q3 are the rig's three test conditions. r01–r03 are the
same three rotameter readings entered as N₂ flows before the scale was known
(see "Flow scale correction"); the rig never ran at them.

## Measured spouting limit

The rig's lowest spouting flow is a reading of **22 on the rotameter's air
scale, with N₂ flowing**, for the 60 g steel charge, found by lowering the flow
from an already spouting bed (your measurement, reported 2026-11-04; scale and
gas confirmed 2026-11-06). That is 22.8 LPM of N₂ at the scale's 20 °C
reference, or **23.2 slpm** at this model's 25 °C reference (see "Flow scale
correction"). Until 2026-11-06 this section read 22.4 slpm, from taking the test
gas to be air.

| | Flow, slpm N₂ | Multiple of the limit |
|---|---|---|
| Step-down | 20 | 0.86 |
| r01 / r02 / r03 | 24 / 26.5 / 30 | 1.03 / 1.14 / 1.29 |
| q1 / q2 / q3 (the rig's tests) | 25.40 / 28.19 / 32.16 | 1.09 / 1.21 / 1.39 |

This is a scoring target, not a model input. The model should hold a spout at
q1 and lose it not far below 23.2 slpm. Because the limit was measured on
falling flow, the matching model test steps down from a running r01 spout
instead of starting from rest.

The plan was to step down from r01's end at t = 3 s. To run alongside r01, it
starts instead from the r01 smoke's end at t = 0.5 s, the only spouting state
that exists yet. That spout is younger, so a collapse is a weaker result than a
hold. If the result is unclear, the same step can be rerun from r01's t = 3 s
state once r01 finishes.

```bash
# continue the r01 smoke at 20 slpm (0.86× the limit) for 2 s
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case r01 \
    --restart-from cases/PIV_rig_3d/r01_smoke05/aws_out \
    --flow-slpm 20 --tstop 2.5 --run-dir-suffix _step20
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/r01_step20/aws_out --stage step_down_20
```

`params/piv_rig_acceptance.yaml` sets the pass and collapse thresholds, written
before any rig result existed. A 1 ms restart dry run at 20 slpm from the smoke's
state confirmed the restart takes the new flow from the deck (source velocity
56.52 m/s, was 67.82) and continues from t = 0.5 s with the smoke's 27,012 parcels.

The closure metric d20 needed one rescaling. C26 counts a cell as spout above
2 m/s of gas velocity, but all the rig's gas seeping through the packed annulus
at y = 20 mm would reach 2.3 m/s at 24 slpm, so a dead spout would score as open.
The rig uses 6 m/s, the same multiple of that seepage velocity as C26 at its
10 slpm.

## First smoke

`cases/PIV_rig_3d/r01_smoke05` ran 0.5 s on AWS (24 slpm, TGS, job `64e3a53e`,
3.52 h on 4 vCPU). Solver health passed: exit 0, no MFiX error, dt steady at
9e-6 s, no parcel below the orifice plane. The regime floor passed over
0.3–0.5 s: d20 0.39, dense top 7 mm.

**One check failed as written, and it was replaced before the longer runs.** The
inlet monitor minus bed top read −1483 Pa (−2.89 W/A) against a limit of above 0.
That monitor sits inside the source cell, which reads about ½ρV² below the row
above it on both models, so it does not read the bed:

| Quantity | Rig r01 | C26 c02 |
|---|---|---|
| Source cell minus outlet (0.3–0.5 s) | −1472 Pa | −766 Pa |
| Row above the source minus outlet (0.3–0.5 s) | +1079 Pa, 2.1 W/A | +832 Pa, 2.0 W/A |
| Jump across the source cell's top, as a share of ½ρV² (0.3–0.5 s) | 0.97 | 0.95 |
| Annulus minus bed top (0.3–0.5 s) | 680 Pa, 1.33 W/A | 575 Pa, 1.39 W/A |

The 3 s C26 c02 runs read the same sign on that monitor (TGS −1.75, BVK
−1.70 W/A), so the gate cannot tell a good run from a bad one. The acceptance
file's reason for it, that the monitor reads a positive jet head, was wrong.
You approved the replacement on 2026-11-05, after seeing this result: the cell
directly above the source minus the bed-top slab, positive and within 0.2–3 W/A.
The smoke reads +2.12 W/A on it over 0.1–0.5 s (C26 c02: +2.05).

The exit velocity check passes unchanged: 0.97 of `ps_v_g` in the cell above the
source, with a gas fraction of 0.92 (C26 c02: 0.97 and 0.96, 0.1–0.5 s). It was
first reported as a second failure at 0.27 because the check was run with a 1.8 mm
radius instead of the 1.35 mm orifice radius, which averaged four annulus cells
into the reading.

Lost parcels: 11 of 27,023 (0.041 %), 22 per second. All 11 were last seen at
cone-wall grid nodes and none near the outlet, which matches 23.2's cut-cell
deletion. At that rate, a 3 s run loses about 0.24 %, within the 0.5 % limit.

## Runs submitted

All four went to AWS Batch on 2026-11-05 in parallel, on 4 vCPU each.

| Case dir | Flow | Simulated time | Job ID | Scoring stage |
|---|---|---|---|---|
| `r01` | 24 slpm | 0–3 s | `e01d2eaf` | `run_r01_3s` |
| `r01_step20` | 20 slpm | 0.5–2.5 s, restart | `99543290` | `step_down_20` |
| `r02` | 26.5 slpm | 0–3 s | `2a8aa443` | `run_r02_3s` |
| `r03` | 30 slpm | 0–3 s | `e01813de`, failed at 0.13 s | not scored |
| `r03_leq200` | 30 slpm | 0.12–3 s, restart of `r03` with `leq_it(1) = 200` | `bdce6454`, finished 2026-11-06 (22.2 h) | `run_r03_3s` |
| `q1` | 25.40 slpm | 0–3 s | `e0a06ceb`, finished 2026-11-07 (21.7 h) | `run_q1_3s` |
| `q2` | 28.19 slpm | 0–3 s | `c62e4a6b`, finished 2026-11-07 (21.8 h) | `run_q2_3s` |
| `q3` | 32.16 slpm | 0–3 s | `cb5d35f0`, finished 2026-11-07 (22.7 h) | `run_q3_3s` |

At the smoke's rate, a 3 s run takes about 21 h and the step-down about 14 h. r02
and r03 had no 0.5 s smoke of their own: their decks differ from r01's only in
flow, and each passed a 1 ms local dry run. Their limits match r01's and were set
before any run above 24 slpm. The pressure check may run close to its 3 W/A limit
at r03, because the row above the source carries jet head that rises with flow.

## r03 failure

r03 (30 slpm) stopped with `DT < DT_MIN` at t = 0.1296 s of 3 s, after 74 min. It
has one gas frame past the startup response, so it cannot be scored.

- **What happened:** dt held near 9e-6 s until t ≈ 0.127 s. Then 58 failed
  iterations (`Run diverged/stalled`, NIT ≥ 15) cut it to 1.33e-7 s in about
  2.6 ms. The last three cuts, to 0.97e-7 s, had no failed iteration: every step
  converged at NIT 2 with the residual falling, and the adaptive dt rule walked
  through the 1e-7 s floor. The stall had already ended.
- **What the jet was doing:** cutting up through a plug on the axis (EP_G
  0.42–0.6 over y ≈ 18–30 mm, peak +2100 Pa, about 4 W/A) during startup. The inlet
  held: the cell above the source read 0.98 × `ps_v_g`, with no parcels below the
  orifice plane and no velocity-limit warning.
- **Replay:** a local restart from r03's t = 0.12 s state, with only output settings
  changed (`cases/PIV_rig_3d/r03/replay_t012`), reproduced the same 58 failed
  iterations at the same time, bottomed at 1.3e-7 s, was back above 5e-6 s by
  t = 0.1304 s and reached t = 0.135 s. It also had a brief second stall at
  t = 0.1344 s.
### Cause

The pressure solve was being cut off. The decks set `norm_g = 0` and leave
`leq_it(1)`, the most BiCGSTAB sweeps MFiX spends on one pressure-correction
solve, at its default of 20. MFiX's keyword note says to raise it with that
setting. A solve here needs about 18 sweeps on average, and when one hits the
limit MFiX uses the unfinished result without a warning.

- **What that does:** the leftover mass error holds the pressure residual at
  1–2e-3, just above the 1e-3 tolerance, until the stall detector fails the step
  at iteration 15, 20 or 25. It also shows as one-step pulses on the bed-top
  pressure monitor (−196 to +32 Pa in the first replay, against a steady 3.7 Pa).
- **Why cutting dt does not help:** in the first replay about 8 % of steps failed
  at every dt from 7e-6 to 1.5e-7 s. Each failure cuts dt by 10 % and six clean
  steps are needed to win one cut back, so above roughly that rate dt runs away
  through any floor. A lower `dt_min` would not have saved the run.
- **Not only r03:** by 7.6 h of wall time r01, r02 and the step-down had 61, 64
  and 79 such recoveries, the deepest at 3.9e-6, 3.5e-6 and 2.3e-6 s. The 3 s C26
  runs on `main` have 10–80 each, the deepest at 1.9e-6 s. r03 differs by one long
  episode. Whether its stronger jet made that episode longer is not established.

### Tests of the fix

All are local restarts from r03's t = 0.12 s state (`cases/PIV_rig_3d/r03/replay_*`).

| Replay | Sweep limit | Result |
|---|---|---|
| First replay, to 0.135 s | 20 | 58 + 2 failed iterations, dt to 1.3e-7 s |
| Stall detection off, to 0.135 s | 20 | steps of 21–50 iterations, two iteration-limit failures near 0.134 s |
| Raised limit, to 0.135 s | 200 | 0 failures, at most 5 iterations in 1,725 steps, bed-top pressure 3–4 Pa |
| Captured stalled state at 0.1342 s, 0.8 ms more | 20 | 3 failed iterations, up to 20 iterations per step |
| Same state, 0.8 ms more | 200 | 0 failures, at most 4 iterations |

Replays are not bit-reproducible: identical reruns drift apart at round-off level
within about 1 ms, so the stall appears on some trajectories and not others. That
is why the last two rows start from one captured state. Over 0.120–0.135 s the
raised-limit replay matches the default-limit ones on jet tip height, centerline
gas velocity (29.8 against 29.8 and 30.0 m/s) and inlet pressure. The cost is
about 5 % per step. Not tested: a full 3 s run, and the effect on the scored
quantities.

### Fix and restart

`leq_it(1) = 200` is now set for this rig only (`params/numerics.yaml`,
`spouted_bed_piv_rig_3d_numerics`); C26 decks still render byte-identical.
`r03_leq200` continues r03 from its last restart state at t = 0.12 s to 3 s:

```bash
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case r03 \
    --restart-from cases/PIV_rig_3d/r03/aws_out --restart-unfinished --run-dir-suffix _leq200
```

Its deck differs from r03's only in the restart type and that line. Two edits
were made by hand in the run dir before submitting: the monitor CSVs were cut
back to t ≤ 0.12 s (nine rows from the abandoned 0.121–0.129 s were dropped), and
r03's three frames from before the restart (t = 0, 0.05, 0.10 s) were copied in so
the frame series is complete. A 0.3 ms local dry run passed (restart read at
0.12001 s, 27,019 parcels, source cell 84.775 m/s, no errors).

r01, r02 and the step-down were left running at the default limit, so r03 will
differ from them in this one numerics setting. They can still fail the way r03
did; if one does, it should be continued the same way from its last restart file.

## Step-down result (20 slpm)

`r01_step20` reached t = 2.5 s in 14.4 h with dt at 9e-6 s throughout (132
recovered steps, none near the floor). It ran at the default `leq_it(1) = 20`.

| Stage `step_down_20` | Value | Needed for `held` | Needed for `collapsed` |
|---|---|---|---|
| Dense top, 1.9–2.5 s | 3 mm (both halves 3 mm) | ≥ 8 mm | < 3 mm |
| d20, 1.5–2.5 s | 0.80 (16 of 20 frames) | < 0.5 | ≥ 0.9 |

**Outcome: `in_between`.** The stage leaves this undecided. Health passed over
0.6–2.5 s: the cell above the source ran at 0.98 × ps_v_g with EP_G 0.92 and sat
+2.12 W/A above the bed top; 0.063 % of parcels were lost; none entered the bore.
`check_smoke.py` passed finish, dt, the inlet velocity and noise. Its S6 fails
at −1.26 W/A because it reads the source cell, which the rig's pressure gate
replaced.

What the bed did (context only, from the 0.05 s particle frames; it does not
change the outcome):

- **Fountain:** 12 mm dense top and a 59 mm p99 at 24 slpm just before the step.
  It was down to 3 mm within 0.25 s of the cut and stayed at 3 mm in every
  0.25 s window to 2.5 s (p99 2–5 mm). The packed bed at t = 0 reads 1 mm, so
  the surface is still being stirred, but there is no fountain.
- **Jet at 20 mm:** closed in 50–100 % of the frames in each 0.2 s window from
  0.5 s on, with no trend. The fast cells carry 0.19 of the inlet gas on average.

So TGS lost the fountain below your measured limit, as the rig does. But the jet
inside the bed is not fully shut, and the dense top sits exactly on the 3 mm
line. The stage's rule for `in_between` is to extend the hold by 1 s from the
t = 2.5 s state and read the last 1 s again, once only. Because the state has
not changed since 0.75 s, the extension will most likely read the same.

## 3 s results (r01, r02)

Both reached t = 3 s in about 23.1 h with dt at 9e-6 s in every 0.5 s window (216
and 271 recovered steps). Both ran at the default `leq_it(1) = 20`.

| Stage `run_r0X_3s`, 2.4–3.0 s | r01, 24 slpm | r02, 26.5 slpm | Needed for `SPOUTS` |
|---|---|---|---|
| Dense top | 12 mm | 70 mm | ≥ 8 mm |
| p50 / p90 / p99 | 4.0 / 29.5 / 62.0 mm | 16.9 / 56.3 / 116.1 mm | |
| d20, 0.5–3 s | 0.46 | 0.39 | < 0.5 |
| Settled: dense top 1.8–2.4 vs 2.4–3.0 s | 10 vs 15 mm, gap 0.33 | 82 vs 72 mm, gap 0.12 | gap above 0.25 is stated |
| **Outcome** | **`SPOUTS`, marginal** | **`SPOUTS`** | |

The settled row uses the 0.05 s particle frames, because the PIV frames start at
2.4 s. Health passed for both over 0.1–3 s. The cell above the source ran at
0.98 × ps_v_g and sat +2.01 and +2.15 W/A above the bed top. Parcel losses were
0.14 % and 0.25 %, and none entered the bore. `check_smoke.py` S6 fails again on
the source cell, which the rig's pressure gate replaced.

**r01 is marginal.** Its d20 is 0.46 against the < 0.5 line, and its dense top
moved by 33 % between the two settled windows, above the stage's 25 %.

**The surface metric is fragile, and r02's surface is wrong.** The stage takes
the bed surface as the 95th percentile of y over parcels at r ≥ 13.5 mm, with no
upper bound, as in C26. r02's reads 46.9 mm, about the cone top. Its bed did not
rise: the outer parcels' median y is 30.1–30.5 mm in both runs, and each radius
band's own 95th percentile is 32.7–34 mm. What lifts it is 6.4 % of those
parcels being airborne above 40 mm (r01: 3.5 %), enough to set the 95th
percentile. So r02's fountain heights are measured from inside its fountain and
are not comparable with r01's.

As a post-hoc check that does not change either outcome, I took the surface from
13.5 ≤ r < 18 mm (inside the 19.12 mm bed edge) instead:

| | Surface | Dense top | p99 |
|---|---|---|---|
| r01 | 32.9 mm | 6 mm (below 8) | 55 mm |
| r02 | 33.0 mm | 11 mm | 99 mm |
| Step-down | 32.4 mm (unchanged) | 3 mm (unchanged) | 2.6 mm |

Dense top moves this much because it is set relative to the peak bin, which the
near-surface layer fills once the surface drops. The 8 mm floor came from C26
with the unbounded definition, so the stage's reading stands. But r01's
`SPOUTS` does not hold under the bounded one. Choosing the definition for the
comparison with your rig is a decision for you, made knowing these numbers.

## 3 s results (q1–q3, r03_leq200)

All four reached t = 3 s (21.7–22.7 h wall each) with dt between 7.3e-6 and
1e-5 s and **no recovered step at all**, where r01 and r02 at the default
`leq_it(1) = 20` had 216 and 271. `r03_leq200` passed t = 0.13 s, where r03
died, without a stall. Health passed in all four over 0.1–3 s: the cell above
the source ran at 0.98 × ps_v_g and sat +1.69 to +2.18 W/A above the bed top;
parcel losses were 0.14–0.29 %, none entered the bore. All four score
**`SPOUTS`**, none marginally.

The six 3 s runs together, in order of flow (multiples of the 23.2 slpm limit):

| Run | slpm | × limit | Dense top | p99 | d20 | Bounded surface | Bounded dense top / p99 | Above rim (50 mm) | Above 100 mm | Max y |
|---|---|---|---|---|---|---|---|---|---|---|
| r01 | 24.00 | 1.03 | 12 mm | 62 mm | 0.46 | 32.9 mm | 6 / 55 mm | 237 (0.9 %) | 8 | 130 mm |
| **q1** | 25.40 | 1.09 | 54 mm | 81 mm | 0.22 | 32.9 mm | 9 / 72 mm | 364 (1.3 %) | 24 | 174 mm |
| r02 | 26.50 | 1.14 | 70 mm | 116 mm | 0.39 | 33.0 mm | 11 / 99 mm | 462 (1.7 %) | 59 | 193 mm |
| **q2** | 28.19 | 1.21 | 110 mm | 165 mm | 0.40 | 33.5 mm | 20 / 148 mm | 664 (2.5 %) | 161 | 273 mm |
| r03_leq200 | 30.00 | 1.29 | 101 mm | 151 mm | 0.06 | 37.6 mm | 84 / 155 mm | 864 (3.2 %) | 211 | 268 mm |
| **q3** | 32.16 | 1.39 | 161 mm | 212 mm | 0.08 | 93.2 → 47.6 mm | 132 / 217 mm | 1134 (4.2 %) | 367 | 329 mm |

Dense top, p99 and d20 are the stage's (window 2.4–3.0 s, d20 0.5–3 s, surface
unbounded). "Bounded" takes the surface from 13.5 ≤ r < 18 mm as in the check
above. The last three columns are parcels per 0.05 s frame over 2.4–3.0 s (one
parcel is one 822 µm particle, 2.2 mg; the share of the 27,023-parcel charge in
brackets). `SPOUTS` needs dense top ≥ 8 mm and d20 < 0.5.

Three things to read from it:

- **The surface metric is unusable above about 26 slpm.** The unbounded surface
  reads 41, 58, 74 and 93 mm for q1, q2, r03 and q3; even the bounded one reads
  37.6 and 47.6 mm for r03 and q3. In every run the median y of the parcels in
  the 13.5–18 mm band is 30.0–30.2 mm, so the bed itself did not rise: airborne
  parcels raining onto the annulus set the 95th percentile. From q2 up, the
  stage's fountain heights are measured from a surface inside the fountain and
  the dense top is not the quantity C26's 8 mm line was set on. The outcomes are
  unaffected (every run is far above 8 mm either way), but **the fountain
  heights for comparison with the rig should be read as height above the
  ~33 mm packed surface**, i.e. the bounded p99 column, or the above-rim and
  max-y counts, which need no surface at all.
- **The fountain grows steeply with flow.** Bounded p99 goes 55 → 72 → 99 → 148
  → 155 → 217 mm from 1.03× to 1.39× the limit, about 4× over a 34 % increase in
  flow. At q3 the model throws 4 % of the charge above the cone rim at any
  instant, and single parcels reach 329 mm, the top of the 305 mm acrylic tube.
  At q1 it is 1.3 % above the rim, with the highest parcels near 170 mm.
- **d20 is not monotonic.** q1 reads 0.22 against r01's 0.46 and r02's 0.39, and
  q2 0.40 against r03's 0.06. The jet at y = 20 mm pulses at every flow and
  0.5–3 s holds 50 gas frames, so a 0.2 difference is about ten frames. It
  decides nothing here, because every run is well under 0.5.

**What this says about TGS.** Everything the rig has told us so far, the model
reproduces: it spouts at the three test flows (1.09×, 1.21×, 1.39×), spouted at
1.03×, and lost its fountain at 0.86× (the step-down). So the model's spouting
limit lies between 20 and 24 slpm, where the rig's 23.2 does. That is a pass on
the only measured quantity, but it is a weak one. The window is 4 slpm wide
(17 % of the limit) and has not been narrowed with a step-down at, say, 22 and
23 slpm; a closure with moderately lower annulus drag than TGS could well put
its limit in the same window (my judgment; no other closure has been run on the
rig). The C26 review found the other closures' annulus drag 2.2–2.6× *lower*
than TGS at the 0.42 floor, which is why they lost C26's spout at its lowest
flow, but whether they would also lose this rig's spout at 24 slpm is untested.

The quantity that can is the fountain. On C26, TGS gave fountains 1.7–3× the
measured ones. Here it predicts, at the rig's three settings, a dense fountain
reaching about 70, 150 and 220 mm above the bed (bounded p99), with grains
visible well up the acrylic tube at 26.5 and grains near the tube top at 30.
Those are the observations to check on the rig, by eye or from a video frame,
against the rim (50 mm above the orifice) and a mark on the tube:

1. At a reading of 24: do grains rise to about 2–3 times the rim height? The
   model says the top of the dense fountain is ~70 mm above the bed, a few
   grains at ~170 mm.
2. At 26.5: does the fountain fill the lower half of the tube (~150 mm above the
   bed, grains to 270 mm)?
3. At 30: do grains reach the top of the tube, and does the fountain hold
   roughly 2.5 g (4 %) of the charge in flight?

If the rig's fountains are a factor of two or more lower, TGS at the 0.42 floor
over-predicts the fountain here as it did on C26, and the drag question reopens
for a closure between TGS and the low-drag group (a `--drag-type` sweep on q1
and q3, or a higher `des_epg_clip`, which lowers TGS's annulus drag). If they are
close, TGS stands for this rig. Until one of those is read off the rig, the
honest statement is: TGS reproduces the spouting limit, and its fountain is
untested.

Commands, read-only:

```bash
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/q1/aws_out --stage run_q1_3s   # q2, q3 likewise
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/r03_leq200/aws_out --stage run_r03_3s
```

The bounded-surface and above-rim numbers came from a scratch script that reuses
`piv_rig_score.frames_in` and the acceptance file's metric block; it is not in
the repo because it is a post-hoc check and the stage definitions have not been
changed.

## Synthetic PIV maps and wall velocity (2026-11-09)

The C26 synthetic-PIV pipeline (`src/post/piv_c26.py`: side-view render of the
parcels at 0.1 mm/px, multipass FFT cross-correlation on consecutive 2 ms
frames, map of the time-mean vector magnitude above the bed, mean downward
velocity in a 4 mm box on the bed wall; settings in `params/piv_c26.yaml`,
unchanged) was run on the six 3 s runs over their 2.4–3.0 s PIV window. The rig
has no scoring target in the repo (your PIV is not digitized), so the maps and
wall series are produced for comparison with it and nothing is scored.

**One definition had to change for the rig.** The pipeline puts the map's
bottom at the bed surface, the 95th percentile of parcel height over the annulus
(r ≥ 15 mm) with no other bound, as C26 masks "the bed annular surface". On this
rig the fountain rains onto the annulus so heavily that this reads 43 / 53 / 61
/ 78 / 90 / 116 mm for r01 / q1 / r02 / q2 / r03 / q3, 10–80 mm above the bed,
and the map would start inside the fountain. The new option
`--bed-surface-max-speed` counts only annulus parcels slower than the given speed
(`params/piv_rig_acceptance.yaml`, `piv_map`: 0.1 m/s, ten times the wall
descent and far below a falling parcel). With it the surface reads 32.0–32.5 mm
in all six runs, the packed bed top (33.2 mm predicted). The option is off by
default; without it the script reproduces HEAD's output on the same frames to
the last digit (checked on r01's first 30 frames), so the C26 scores are
unchanged. The file prefix follows the manifest (`piv_rig_piv_*` here,
`c26_piv_*` for C26), and the wall series is now written out.

| Run | slpm | × limit | Map mean / max [m/s] | Wall PIV, mean ± sd [mm/s] | Wall, visible parcels [mm/s] | 5–95 % of the wall series [mm/s] | Pulse |
|---|---|---|---|---|---|---|---|
| r01 | 24.00 | 1.03 | 0.18 / 0.38 | 10.1 ± 26 | 9.9 | −36 … +50 | 17 Hz |
| **q1** | 25.40 | 1.09 | 0.20 / 0.37 | 10.5 ± 26 | 10.2 | −32 … +49 | 18 Hz |
| r02 | 26.50 | 1.14 | 0.22 / 0.45 | 10.8 ± 22 | 10.5 | −33 … +50 | 18 Hz |
| **q2** | 28.19 | 1.21 | 0.21 / 0.44 | 13.5 ± 31 | 13.5 | −40 … +56 | 18 Hz |
| r03_leq200 | 30.00 | 1.29 | 0.23 / 0.48 | 12.9 ± 21 | 12.2 | −21 … +47 | 20 Hz |
| **q3** | 32.16 | 1.39 | 0.21 / 0.41 | 12.1 ± 17 | 11.3 | −19 … +39 | 20 Hz |

Wall box: 4 mm square at x = 0 on the front wall, centred at 0.64 × the bed
surface (20.5–20.8 mm), downward positive; "visible parcels" is the mean of the
rendered parcels' own velocities in the box, a check on the PIV. Averages over
2.4–3.0 s (299 ± 1 pairs). The pulse is the strongest peak of the wall series'
spectrum (2 ms sampling, 0.6 s record, so ± 2 Hz).

What the results show:

- **Wall descent is 10–13.5 mm/s and nearly flat in flow:** +20 % from 1.03× to
  1.21× the limit, then no further rise (q3 is below q2). C26's experiment rose
  linearly with flow (0.93 → 2.55 mm/s over 10 → 14 slpm, Fig. 6d) and its TGS
  model ran 2.7–3.5× above it. The rig values are 2–4× C26's model values
  (3.3–7 mm/s); a smaller charge of heavier grains at 2–3× the flow is a
  different bed, so no inference from C26 carries over, and whether these are
  right is what your wall PIV decides. The visible-parcel means agree with the
  PIV means to 0.1–0.9 mm/s, so the PIV reads the parcels it sees.
- **The wall is not creeping, it is pulsing.** The 4 mm box swings between about
  −35 and +50 mm/s at 17–20 Hz, five times the mean either way; the 50 ms moving
  average still wanders over 0–25 mm/s. The whole annulus heaves with the jet,
  which the step-down also showed (≈15 Hz at 20 slpm). A 430 fps camera on your
  rig resolves this directly, and the frequency is a second number to compare
  that does not depend on the surface definition or the drag closure's fountain.
- **The maps have their largest mean speeds at the sides, not in the spout.**
  On the axis the mean-vector magnitude is 0.02 m/s at the surface, rising to
  0.17 (r01) – 0.31 m/s (r03, q3) at 20–35 mm; at x = ±15–25 mm it is 0.35–0.48
  m/s. The map is |time mean of the vectors| (C26's definition), so in the
  fountain core the rising and falling grains cancel, and the sides, where
  grains only fall, keep their speed. The maps grow with flow mostly by the
  axis column filling in (r01 → r03 doubles it) and by the fall zone widening.
  The map spans x = ±25.5 mm; its outer 6 mm at the bottom lie outside the glass
  cone and read zero (dark corners in the figures).
- **The map maximum does not grow with the fountain height.** Map max is
  0.37–0.48 m/s in every run while the bounded p99 fountain height goes 55 → 217
  mm, because the time-mean magnitude saturates near a grain's fall speed over
  the 46 mm the map covers. Fountain height and these maps are therefore
  separate comparisons.

Files in `results/piv_rig/`: `piv_rig_piv_<run>.csv` (summary row),
`piv_rig_piv_map_<run>.csv` (map, top row first, x from −R_c to R_c),
`piv_rig_piv_wall_<run>.csv` (t, wall PIV, visible parcels) and
`fig_piv_rig_piv_<run>.png` for r01, q1, r02, q2, r03_leq200 and q3. Run with

```bash
MPLBACKEND=Agg .venv/bin/python -m src.post.piv_c26 cases/PIV_rig_3d/q1/aws_out \
    --out-dir results/piv_rig --bed-surface-max-speed 0.1      # q2, q3, r01, r02, r03_leq200 likewise
```

To compare with your PIV: the map's grid is 100 columns over the 51 mm vessel
width and 91 rows over 46.4 mm above the bed surface (the aspect of C26's 14 slpm
panel, chosen only because it is the nearest flow; `panel_flow_slpm` in the CSV
means nothing for the rig). Resample your PIVlab mean-magnitude map onto it and
the C26 metrics (`map_metrics` in `piv_c26.py`: CC, SSI, MSE) apply as they are.
The wall box should be the same 4 mm at the same height on your images.

## First comparison with the rig's PIV (2026-11-09)

Your PIVlab output sits in `experimental-results/` on this branch (maps, window
CSVs and summaries are in git; the `.mat` vector files stay local): nine spout videos `MS/IS/OS 01–03 _S` (13.08 px/mm, ~4 ms pairs,
1230–2020 pairs over ~10 s, windows 128/64/48/32 px, 1.83 mm grid, a 52.4 ×
104.6 mm field) and nine wall videos `_W` (36.4 px/mm, a 17 × 19 mm box on the
glass at mid-bed, 119–479 pairs at 0.025–0.1 s). Each `.mat` holds the per-pair
vectors, so the comparison below is on the fields, not the PNGs. Two things are
assumed and need your confirmation: **MS / IS / OS are the readings 24 / 26.5 /
30 (q1 / q2 / q3)**, in that order, which the speeds and fountain heights
support; and **the spout field's bottom edge is the cone rim** (y = 50 mm,
17.5 mm above the bed), because the field is as wide as the rim and your grains
fill its full width down to the bottom row, which is impossible inside the
38 mm-wide cone at the bed surface.

For a like-for-like comparison the model was rendered with your camera
(`results/piv_rig/exp_compare.py`: same px/mm, 4 ms pairs, windows, grid,
field, and PIVlab's particle mask of ≥ 100 bright pixels per window) over
2.4–3.0 s (150 pairs). Figures: `results/piv_rig/fig_rig_vs_exp_maps_rim.png`
(and `_bed.png` for the other field-bottom hypothesis).

### Fountain maps: not consistent

| | Top of the fountain (vectors in > 20 % of pairs), mm above the rim | Mean speed in the fountain [mm/s] | \|mean vector\| [mm/s] | Shape |
|---|---|---|---|---|
| Exp MS01–03 | 16, 18, 10 | 93–141 (median), p95 ~210 | 75–102 | full width, flat-topped, slow core at the top centre |
| Model q1 | 28 | 294, p95 344 | 189 | narrow cone, ±15 mm at the rim |
| Exp IS01–03 | 34, 46, 53 | 178–183, p95 ~225 | 45–76 | full width, slow core at 30–40 mm |
| Model q2 | 43 | 284, p95 428 | 130 | narrow cone |
| Exp OS01–03 | 53, 83, 42 | 177–193, p95 ~230 | 31–57 | full width, OS02 to 83 mm |
| Model q3 | 74 | 381, p95 450 | 83 | cone, ±22 mm at the rim |

- **Height:** the model's fountain top lies inside the replicate scatter at
  q2 and q3 and is about twice too high at q1. The fountain-height question
  from the 3 s results is therefore answered at the two higher flows (not a
  factor of two off) and open at the lowest.
- **Shape and density:** your fountain fills the tube's full width from the
  rim up to a sharp top and holds vectors in ~80 % of pairs everywhere below it;
  the model's is a cone on the axis whose presence decays smoothly with height
  and never fills the width. Your fountain carries many more grains in flight,
  spread to the wall; the model's carries fewer, concentrated near the axis.
- **Speed:** model grains move 1.5–2× faster (mean speed 280–380 vs
  130–200 mm/s). Your maps also show a slow core (60–100 mm/s) at the top
  centre, the turning region of a dense fountain, which the model does not
  have. Caveat on your side: streaked grains in a ~4 ms exposure bias PIV low,
  but not by a factor of 2.

### Filming: more of the fountain below, not above

The field already contains the whole fountain at MS and IS and all but the
sparsest grains at OS (OS02 has vectors in > 5 % of pairs up to 98 mm, 7 mm
below the field top). What it misses is the 17.5 mm between the bed surface and
the rim, which the model says is where most of the solids motion is: the
grains that hop out of the spout and fall back within 1–2 cm, and the fountain
base. If the cone is visible to the spout camera as it is to the wall camera,
start the field at the bed surface (y ≈ 33 mm); at 13 px/mm the same sensor
then reaches 138 mm above the orifice, which still covers the > 20 % presence
top at OS (83 mm above the rim = 133 mm). Alternatively keep the present field
for the OS runs and add a lower one. More height is only needed if the full-scale
runs are to capture the sparse top.

### Wall velocity: flat in flow in both, but the model is 6–20× faster

| | Downward wall velocity [mm/s] |
|---|---|
| Exp MS01–03 (dt 0.1 s) | 1.24, 1.44, 0.44 |
| Exp IS01–03 (dt 0.1 s) | 1.20, 0.98, 0.69 |
| Exp OS01–03 (dt 0.05 / 0.025 / 0.05 s) | 1.23, 5.86, 3.00 |
| Model q1 / q2 / q3, parcels within 1 mm of the glass over the same 13–33 mm box | 8.7 / 12.2 / 11.0 |
| Model, 4 mm box at 0.64 H (C26's definition) | 10.5 / 13.5 / 12.1 |

Both are flat between the two lower flows. Your values are the same order as
C26's experiment (0.93–2.55 mm/s at 10–14 slpm), and the model is 6–20× above
yours where C26's TGS model was 2.7–3.5× above C26's. Your profile across the
box is nearly uniform (±20 %); the model's wall layer peaks at 15–20 mm/s just
above the glass bore (13–16 mm) and slows to 6–8 mm/s at the surface.

Two checks on your side before this is taken as final: (1) **the wall videos'
frame rate.** The `_W` series are 12 s long at 0.025–0.1 s per pair (40 fps
nominal) while the `_S` series are 12 s at ~4 ms (~250 fps). If the wall
videos were recorded in a slow-motion mode and the file carries the playback
rate, every wall velocity is low by that ratio, and a factor of 6–8 is exactly
the gap. (2) **`max_disp_px = 12`** caps the measurable velocity at 3.3 mm/s
for a 0.1 s pair, so the OS wall results at 0.1 s (`_OS_W_stride4`: OS02 8 %
valid) are clipped; only the 0.025–0.05 s OS values above are usable, and they
scatter 1.2–5.9 mm/s between replicates.

### What it says about the drag closure

If the wall frame rate holds up, the model circulates solids far too fast and
throws them too hard: too few grains in flight, too fast, too close to the
axis, with a wall layer descending an order of magnitude faster than yours. That
is the C26 review's TGS result (annulus drag 2.2–2.6× the other closures at the
0.42 floor; wall velocity 3× too high) in a sharper form. Since the model
spouts comfortably at 1.09–1.39× your limit, there is room to lower the drag
without losing the spout: the next runs are q1 and q3 with a lower-drag closure
or a higher `des_epg_clip`, scored on these three observables (fountain top,
presence across the width, wall velocity) rather than on the C26 maps.

## Flow scale correction (2026-11-06)

The rig meters N₂ through a float rotameter with an air scale, valve on the
inlet. The flows 24, 26.5 and 30 and the spouting limit of 22 are readings on
that scale. r01–r03 took them as slpm of N₂. Your conversion is

    Q_N₂ = reading × √(M_air / M_N₂) × √((101.325 + P_back) / 101.325) × √(T_cal / T)

with P_back = 0.0085 × reading² + 0.5 kPa (modeled: orifice at an assumed
discharge coefficient of 0.8, plus 0.5 kPa for the bed), T_cal = 20 °C and
T = 21.7 °C. The inputs are in `params/sweep_piv_rig.yaml` (`rotameter`), the
formula is `rotameter_standard_flow` in `src/correlations.py`, and a test
recomputes the q flows from them. The result is taken to be at the scale's
20 °C reference (assumed; the note does not say), so it is multiplied by
298.15 / 293.15 for this model's slpm.

| Reading | P_back | LPM N₂ at 20 °C | slpm at 25 °C | Run at | Run was low by |
|---|---|---|---|---|---|
| 22 (limit) | 4.6 kPa | 22.81 | 23.20 | | |
| 24 | 5.4 kPa | 24.98 | 25.40 (q1) | 24 (r01) | 5.5 % |
| 26.5 | 6.5 kPa | 27.72 | 28.19 (q2) | 26.5 (r02) | 6.0 % |
| 30 | 8.2 kPa | 31.62 | 32.16 (q3) | 30 (r03) | 6.7 % |

How well the true flow is known:

- **Meter accuracy:** ±4 % of the 30 LPM full scale, ±1.2 LPM, about ±5 % at
  these flows. This is as large as the whole correction. It is mostly common to
  all readings, so multiples of the limit are better known than absolute flows.
- **Back pressure:** a discharge coefficient of 0.6 or 1.0 instead of 0.8 moves
  the flow at a reading of 24 by +1.8 % or −0.8 %; 3 kPa of tubing loss by
  +1.4 %; a 1.0 kPa bed (the model reads about 1.0) by +0.2 %. One gauge
  reading at the rotameter outlet per setting would replace the model.

What this changes:

- **r01–r03 are not the rig's test conditions.** They remain valid model runs
  at 1.03×, 1.14× and 1.29× the limit, and the step-down at 0.86×.
- **The limit result stands with new multiples.** The model lost its fountain
  at 0.86× and scored `SPOUTS` at 1.03×, marginally (see "3 s results").
- **The comparison with your fountain and PIV needs q1–q3.** Your first test
  flow, 25.40 slpm, lies between r01 and r02.

q1–q3 decks differ from r01's only in name, flow and `leq_it(1) = 200`, which
the rig's decks now carry (r01 and r02 ran at 20). Each passed a 1 ms local dry
run: exit 0, no error, source velocity equal to `ps_v_g`, 27,022–27,029
parcels. They were submitted on 2026-11-06 (see "Runs submitted").

```bash
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case q1,q2,q3
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/q1/aws_out --stage run_q1_3s
```

The q stages reuse r01's limits and windows unchanged. They were added after
the r01 and r02 results were known.

## Compressed air variant (a1–a3, 2026-11-08)

`a1`–`a3` run the same three rotameter readings with compressed air instead of
N₂. Only the gas and the flow change; geometry, particles, mesh, closures and
numerics are those of q1–q3.

**The flows.** The rotameter has an air scale, so with air flowing the
molar-mass factor √(M_air / M_gas) in the conversion above is exactly 1. The
pressure and temperature factors stay. The back-pressure model also stays: the
float fixes ρQ² = ρ_cal × reading², and the orifice drop is ρQ² / (2 Cd² A²), so
a given reading gives the same P_back in either gas.

| Case | Reading | P_back | LPM air at 20 °C | slpm air at 25 °C | ṁ | Orifice velocity | `ps_v_g` |
|---|---|---|---|---|---|---|---|
| a1 | 24 | 5.4 kPa | 24.56 | 24.98 | 4.910e-4 kg/s | 72.7 m/s | 70.59 m/s |
| a2 | 26.5 | 6.5 kPa | 27.26 | 27.72 | 5.448e-4 kg/s | 80.7 m/s | 78.33 m/s |
| a3 | 30 | 8.2 kPa | 31.09 | 31.63 | 6.217e-4 kg/s | 92.1 m/s | 89.38 m/s |

**The gas.** `air_25C` (79 % N₂, 21 % O₂ by mole, as Case V's compressed air):
1.179 kg/m³ and 1.854e-5 Pa·s, against N₂'s 1.145 and 1.800e-5. Argon is left
out, which makes the density 0.4 % below real dry air.

**What to expect.** At the same reading the jet momentum flux ρU² is the same in
both gases, up to that 0.4 %. Air has 1.3 % more mass flow, 1.7 % less velocity
and 3.0 % more viscosity than N₂. So a1–a3 should look much like q1–q3; a
difference between them is more likely run-to-run scatter than a gas effect,
and the ±1.2 LPM meter accuracy is larger than the change in flow.

**Assumptions.** The compressed air reaches the meter at room temperature
(71 °F; 1 K moves the flow by 0.17 %) and the spouting limit stays at a reading
of 22 in air, which is 22.81 slpm air (`air_equiv_slpm`). That limit has not been
measured in air.

The stages `smoke_a1` and `run_a{1,2,3}_3s` reuse the N₂ limits and windows. They
were added after the N₂ results were known and before any air result.

```bash
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case a1,a2,a3
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case a1 --tstop 0.5 --vtk-dt-background 0.005 --run-dir-suffix _smoke05
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/a1_smoke05/aws_out --stage smoke_a1
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/a1/aws_out --stage run_a1_3s     # a2, a3 likewise
```

The a1–a3 decks each passed a 1 ms local dry run (exit 0, no error, source cell
at `ps_v_g`, 27,022–27,025 parcels). The q1–q3 decks render byte-identical with
this change.

**Smoke (`a1_smoke05`, 0.5 s, job `799cafa9`).** Health and the regime floor both
pass, which is the stage's condition for the 3 s runs. Over 0.1–0.5 s the cell
above the source reads 0.98 × `ps_v_g`, EP_G 0.925 and +1037 Pa = +2.02 W/A
(r01's smoke: 0.97, 0.920, +2.12), and parcels go from 27,025 to 27,016
(0.033 %). Over 0.3–0.5 s, d20 is 0.42 and the dense top 63 mm above a 41.8 mm
surface. That dense top comes from the unbounded surface and a 0.5 s window, so
it clears the floor and says nothing about the fountain's height. `check_smoke.py`
passes everything except S6 (source-cell pressure, −1818 Pa), the gate replaced
on 2026-11-05.

**Submitted 2026-11-08:** `a1` (`8833286e`), `a2` (`0eae1536`) and `a3`
(`2eb81258`), 3 s on 4 vCPU each. All three `SUCCEEDED` on 2026-11-09 after
21.2–22.2 h.

### 3 s results in air

All three reached t = 3 s with dt 3.5e-6 to 1e-5 s (median 9e-6) and no recovered
step, and all three score **`SPOUTS`**. `a2` and `a3` pass health. **`a1` fails
health** on `no_bore_entry` (below). Air against N₂ at the same rotameter reading,
each a single run:

| | a1 air | q1 N₂ | a2 air | q2 N₂ | a3 air | q3 N₂ |
|---|---|---|---|---|---|---|
| Flow [slpm] | 24.98 | 25.40 | 27.72 | 28.19 | 31.63 | 32.16 |
| Health | **FAIL** | PASS | PASS | PASS | PASS | PASS |
| Cell above source − bed top [W/A] | +2.04 | +1.86 | +1.81 | +2.18 | +1.84 | +1.78 |
| Parcels lost [%] | 0.200 | 0.196 | 0.189 | 0.285 | 0.285 | 0.266 |
| d20 | 0.46 | 0.22 | 0.24 | 0.40 | 0.10 | 0.08 |
| Bounded dense top [mm] | 9 | 9 | 26 | 20 | 114 | 132 |
| Bounded p99 [mm] | 82 | 72 | 131 | 148 | 169 | 217 |
| Parcels above the rim | 362 | 364 | 673 | 664 | 1150 | 1134 |
| Parcels above 100 mm | 39 | 24 | 135 | 161 | 328 | 367 |
| Mean frame max y [mm] | 195 | 174 | 256 | 273 | 297 | 329 |
| Wall PIV [mm/s] | 10.2 | 10.5 | 11.9 | 13.5 | 13.1 | 12.1 |
| Fountain top above the rim [mm] | 32 | 28 | 49 | 43 | 65 | 74 |
| Mean speed in the fountain [mm/s] | 301 | 294 | 321 | 284 | 381 | 381 |

Windows: d20 over 0.5–3 s, health over 0.1–3 s, everything else over 2.4–3.0 s.
Definitions are those of the q1–q3 tables; the scratch scripts reproduced the
published q1–q3 values before being applied to air. The last two rows are the
experiment-camera render with the field bottom at the rim. `a3`'s unbounded dense
top is not settled: halves 110 / 150 mm, a gap of 27 %, above the 25 % line.

**Air against N₂.** The synthetic-PIV maps correlate at CC 0.93 / 0.95 / 0.94
(SSI 0.92 / 0.92 / 0.90) with the same-reading N₂ map, and the above-rim counts
agree within 2 %. The tails differ more: bounded p99 is +14 %, −12 % and −22 %
against q1–q3, and d20 moves by up to 0.24. The jet momentum differs by 0.4 %, the
differences have no consistent sign, and there are no replicates, so these read
as run-to-run scatter, but this set cannot prove that.

**Against the rig (N₂ PIVlab runs).** The air runs differ from the experiment as
q1–q3 do: fountain top 32 / 49 / 65 mm above the rim against MS 10–18, IS 34–53
and OS 42–83, mean grain speed 300–380 mm/s against 93–193, and the same narrow
cone instead of a full-width fountain
(`results/piv_rig/fig_rig_vs_exp_maps_rim_air.png`). Wall PIV is 10–13 mm/s, as
in q1–q3. MS / IS / OS = readings 24 / 26.5 / 30 and the rim as the field bottom
remain assumed.

**`a1`'s failure.** One 813 µm parcel of 27,025 dropped into the bore during
start-up: y = −0.38 mm and falling at t = 0.05 s, on the floor of the source cell
(y = −2.03 mm) by 0.1 s, and there for the remaining 2.9 s with zero vertical
velocity. It takes 2 % of the source cell's volume, which is why that cell's
velocity ratio reads 1.02 instead of 1.00. The likely reason it stays is an
estimate, not a verified force balance: MFiX applies −∇P · V_p to parcels
(`des/calc_pg_grad.f`), and the source cell sits 2808 Pa below the row above it,
about 3.2e-4 N downward, 15 × the parcel's weight and more than an isolated-sphere
drag of 1.8e-4 N at the cell's 36 m/s mean gas speed. The entry looks like chance:
`a1_smoke05`, the same deck, had none, and neither did `a2`, `a3` or q1–q3. The
readings above the source are in family with the other runs (0.98 × `ps_v_g`,
EP_G 0.924, +2.04 W/A), but the gate stands, so `a1` is recorded as a health FAIL
and its numbers carry that flag. It matters for `s1`, whose comparison baseline
is `a1`.

```bash
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/a1/aws_out --stage run_a1_3s     # a2, a3 likewise
MPLBACKEND=Agg .venv/bin/python -m src.post.piv_c26 cases/PIV_rig_3d/a1/aws_out \
    --out-dir results/piv_rig --bed-surface-max-speed 0.1
.venv/bin/python results/piv_rig/exp_compare.py model cases/PIV_rig_3d/a1/aws_out a1_rim.npz 50
RIG_EXP_DIR=experimental-results .venv/bin/python results/piv_rig/exp_figure_air.py . rim results/piv_rig/fig_rig_vs_exp_maps_rim_air.png
```

## Steel contact values (s1–s3, 2026-11-09)

`s1`–`s3` are `a1`–`a3` with the contact values of steel in place of C26 Table
1's: restitution 0.9 for both pairs (was 0.5) and friction 0.3 for both pairs
(was 0.1). The compressed-air cases are the ones the rig will run from now on
(cheaper to replicate), so this is where the first model change goes.

**Why these two.** The first comparison with the rig's PIV (above) found the
model's grains dying where they land (no rebound above the annulus: upward
speeds there are 0.02–0.04 m/s where e = 0.5 would give ≥ 0.17 for a grain
falling 30 mm), in a narrow, sparse fountain 1.5–2× faster than the rig's, while
the rig's fountain fills the tube width with slower grains; and the model's wall
layer 6–20× faster than measured. C26 Table 1's 0.5 / 0.1 were carried over for
lack of rig values. Steel spheres are nearer e ≈ 0.9 and μ ≈ 0.3, the values the
Case V DEM block already uses for hard particles. Both are **assumed**, not
fitted: they were set before any run with them, and the rig data they will be
compared with are the ones above. Drag is unchanged (TGS, clip 0.42): the drag
question waits for the rig's longer re-runs, since its discriminating
observables (wall velocity, spout speed) are the ones still uncertain on the
experiment side (wall-camera frame rate; OS replicate scatter).

**Why new ids.** `a1`–`a3` had finished on Batch, unpulled, when this was
added, and `src/aws/submit.py` writes a case's results to
`s3://triso-cfd-mfix/results/<id>/`; re-submitting the same ids would overwrite
them. `a1`–`a3` as run stay the air-vs-N₂ check at C26's contacts; `s` vs `a`
isolates the contact change.

**How.** `params/geometry.yaml` gains `spouted_bed_piv_rig_3d_dem_steel`, the
rig DEM block (YAML merge) with the four values replaced and sourced. A sweep
row may now name its DEM block with `dem_case` (the same pattern as `gas_case`;
default the rig's block; an unknown name is refused). The builder records
`dem_case` in the manifest and the deck's contact-block comment names it.
Stages `smoke_s1` and `run_s{1,2,3}_3s` reuse the N₂ limits and windows (set
before any result with these values). The `s` decks differ from the `a` decks
only in name, the four contact values and that comment; STL md5 `f24d279d`
unchanged; q1–q3 and the C26 decks are unaffected (409 tests pass, including
six new ones on the rows, the deck values and the refusal).

```bash
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case s1,s2,s3
.venv/bin/python -m src.run_C26_3d --rig piv_rig --case s1 --tstop 0.5 --vtk-dt-background 0.005 --run-dir-suffix _smoke05
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/s1_smoke05/aws_out --stage smoke_s1
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/s1/aws_out --stage run_s1_3s     # s2, s3 likewise
```

**Dry runs (1 ms, local 23.2 image, 4 ranks, one at a time).** All three exit 0
with no MFiX error or warning, 12,656 facets read and 0 ignored, 27,027 / 27,023
/ 27,023 parcels and none lost. MFiX does not echo the contact values, but it
sets the DEM step from them: DTSOLID is 2.08782 µs against 2.13684 µs for
a1/q1, ratio 0.97706; the linear-spring collision time scales as
1/√(1 − ln²e / (π² + ln²e)), which gives 0.9771 for 0.5 → 0.9, so the deck's
restitution was read.

**Submitted 2026-11-09** (user's decision: straight to 3 s, no smoke stage, since
the decks differ from the passed `a1` smoke by four contact values only): `s1`
(`203ad7e9`), `s2` (`9fab5352`) and `s3` (`108ba4d5`), 3 s on 4 vCPU each,
about 22 h expected. Commits `1edb35c` (synthetic PIV) and `291201e` (a1–a3,
s1–s3).

**What to read from them.** `s` against `a` at the same flow: fountain top,
presence across the width at rim height, mean grain speed in the fountain and
the wall-box velocity, all by the synthetic-PIV route above
(`results/piv_rig/exp_compare.py` rendered on the experiment's camera). The
expectation, stated before the runs: a wider and denser fountain with slower
grains and a slower wall layer. A result in the other direction, or no change,
rules the contact values out as the explanation and leaves drag and the gas
split (plug bypass) as the candidates.

## Contact and wall parameters against the 2026-11-15 experiment (2026-12-03)

This section covers the runs made after `s1`–`s3` and their comparison with the
rig's second PIV session. In short: friction 0.3 with wall adhesion and wall
rolling friction (`fw1`–`fw3`) is the closest set so far. It matches the wall
layer at all three flows and is the best set on the fountain at the mid and
high flows. At the low flow its fountain is a poor match, and the baseline `a1`
is closer. The wall values are assumed, each was run once, and no comparison
here has a pass threshold, so nothing is validated.

### The runs

All use 60 g of steel balls (822 µm in the model) in compressed air at readings
24 / 26.5 / 30 (24.98 / 27.72 / 31.63 slpm), TGS drag, gas-fraction floor 0.42,
3 s. The suffix 1 / 2 / 3 is the flow. Only the DEM block differs
(`params/geometry.yaml`, selected by `dem_case` in `params/sweep_piv_rig.yaml`).

| Set | Ball and wall friction | Restitution | Wall adhesion | Wall rolling friction | Block |
|---|---|---|---|---|---|
| `a` | 0.1 | 0.5 | none | none | `spouted_bed_piv_rig_3d_dem` |
| `s` | 0.3 | 0.9 | none | none | `…_dem_steel` |
| `f` | 0.3 | 0.5 | none | none | `…_dem_friction` |
| `e` | 0.1 | 0.9 | none | none | `…_dem_restitution` |
| `w2` (mid flow only) | 0.1 ball, 0.4 wall | 0.5 | 5 ball weights | none | `…_dem_wetwall` |
| `fw` | 0.3 | 0.5 | 5 ball weights | 0.1 | `…_dem_friction_wetwall` |

`f` and `e` take the steel block's two changes one at a time (your request of
2026-11-20), because `s` changed both and lost the spout at the low flow. `w2`
(2026-11-23) and `fw` (2026-11-30) add a wall pull as a stand-in for a water
film on the tube wall, which you suspected.

### Where the wall values come from

Every value below is assumed and was set before any run with it. None was
tuned to the experiment. The reasoning is in the comments of
`params/geometry.yaml` (lines 1128–1185) and is repeated here because it is
written nowhere else.

- **Adhesion, 5 ball weights (1.08e-4 N).** A water bridge between one ball and
  a fully wetted wall holds at most 4πRγ = 3.7e-4 N, 17 ball weights. Five is
  about 30 % of that bound. Why 30 % and not another fraction is not recorded.
- **Adhesion range.** Constant below a 20 µm gap and gone by 40 µm, "a thin
  water film". No derivation.
- **How it is applied.** MFiX 23.2 has no liquid-bridge model, so its van der
  Waals wall force stands in, with the ball-ball Hamaker constant at zero. It
  acts on every wall, the cone included.
- **Wall rolling friction, 0.1.** `w2` left the wall layer moving, presumably
  because the balls roll. A lone ball on the 60° cone wall under the wall pull
  is held above 0.079 (`tests/test_make_case_piv_rig.py` recomputes it); 0.1 is
  just above that.
- **Friction 0.3.** The Case V block's value for hard particles. Of `a`, `s`,
  `f` and `e`, only friction 0.3 with restitution 0.5 keeps the spout at all
  three flows while slowing the wall layer.

### Scores (fountain window 2.4–3.0 s, spout-closed share over 0.5–3 s)

All ten runs exit 0 at t = 3 s. Stages `run_<id>_3s` of
`params/piv_rig_acceptance.yaml` reuse r01's limits and were added before each
set's results.

| Run | Outcome | Health | Spout-closed share (d20) | Parcels lost | Parcel height above the orifice, p99 / p99.9 (mm) |
|---|---|---|---|---|---|
| `f1` / `f2` / `f3` | SPOUTS ×3 | PASS ×3 | 0.14 / 0.08 / 0.06 | 0.07 / 0.06 / 0.12 % | 57 / 89, 74 / 111, 102 / 160 |
| `e1` / `e2` / `e3` | NO SPOUT, SPOUTS, SPOUTS | FAIL (`no_bore_entry`), PASS, PASS | 0.48 / 0.30 / 0.12 | 0.13 / 0.25 / 0.24 % | 37 / 41, 42 / 50, 52 / 63 |
| `w2` | SPOUTS | PASS | 0.26 | 0.12 % | 80 / 153 |
| `fw1` / `fw2` / `fw3` | SPOUTS ×3 | PASS ×3 | 0.08 / 0.02 / 0.00 | 0.02 / 0.02 / 0.13 % | 67 / 119, 94 / 163, 124 / 228 |

- **Restitution, not friction, collapsed the `s` fountains.** The `e` runs
  reproduce `s1`–`s3` (dense top 6 / 13 / 24 mm against 4 / 9 / 25).
- **The score's dense top is not used here.** Its bed surface (95th percentile
  of parcel height at r ≥ 13.5 mm) reads up to 99 mm in `f`, `w2` and `fw`
  because fountain rain enters the percentile; parcels slower than 0.1 m/s put
  the bed at 32–33 mm in every run. This is the fragility noted under "3 s
  results (r01, r02)". The heights above are absolute, from every 10th frame of
  the window; the score's own numbers are in `results/run_log.csv`.
- **`fw` fountains are taller than `f`'s** at every flow, and some `fw3`
  parcels reach the top of the domain.
- **`fw1` varies within the window.** Its dense top is 87 mm in 2.4–2.7 s and
  65 mm in 2.7–3.0 s, a 25 % change, right at the line the acceptance file says
  to report. Whether that is drift or pulsing is not determined.
- **`check_smoke.py` on `fw1`–`fw3`:** finish, timestep and inlet checks pass.
  S6 fails (−4.4 / −5.7 / −8.0 W/A), as on every rig run: it reads the source
  cell, which the 2026-11-05 pressure gate replaced; that gate reads +1.2 W/A.

### How the comparison is made

The 2026-11-15 session filmed 60 g of 0.8 mm steel balls in compressed air at
the three readings (MS / IS / OS), three replicates each (04–06): the fountain
through window S (iPhone, 240 fps, 26.0 s per clip) and the wall layer through
window W (Pi camera, 100 ms pairs, 60–90 s). `src/post/piv_rig_expmatch.py` puts the
model through the experiment's processing instead of its own:

- **Window S.** The model's parcels over 2.4–3.0 s are rendered into the camera
  of the matching `05` run (image size, px/mm, axis, lip row, cone mask), as
  297–299 pairs at 4 ms. PIVlab then runs with the experiment's settings, and
  `make_piv_maps.m` builds the same |time-mean velocity| window map. Scores are
  C26's (CC, SSI, MSE) on the cells valid in both maps, against the mean of the
  three replicates.
- **Window W.** The experiment's wall ROI is placed on the model's cone wall by
  its distance below the bed-surface line. The model's wall-layer parcels inside
  it give the median over 1 mm cells of |time-mean velocity| in the wall plane,
  the experiment's `median_meanvel`.

The model contributes 0.6 s against the experiment's 26 s per clip, so its maps
are noisier than the experiment's.

### Wall layer

Median of |time-mean velocity| in the wall plane [mm/s]; model over 2.4–3.0 s,
experiment over 60–90 s per replicate.

| | Low (MS) | Mid (IS) | High (OS) |
|---|---|---|---|
| Experiment, replicates 04 / 05 / 06 | 0.54 / 0.00 / 0.00 | 1.06 / 0.10 / 0.22 | 0.95 / 0.04 / 0.01 |
| `a` | 9.31 | 9.30 | 9.63 |
| `e` | 9.12 | 12.53 | 12.91 |
| `s` | 3.33 | 5.10 | 7.03 |
| `f` | 3.55 | 4.52 | 4.51 |
| `w2` | | 7.27 | |
| **`fw`** | **0.31** | **0.48** | **0.45** |

`fw` is the only set inside the experiment's replicate range, at all three
flows. Every other set is 3–13 mm/s.

### Fountain maps

Against the replicate mean, model window 2.4–3.0 s. Median speed is over the
cells valid in both maps.

| Flow | Run | CC | SSI | MSE [m²/s²] | Window median, model vs experiment [mm/s] |
|---|---|---|---|---|---|
| Low | `a1` | 0.82 | 0.68 | 0.0062 | 109 vs 39 |
| Low | `f1` | 0.40 | 0.58 | 0.0168 | 161 vs 38 |
| Low | **`fw1`** | 0.08 | 0.63 | 0.0109 | 139 vs 39 |
| Mid | `a2` | 0.34 | 0.77 | 0.0049 | 117 vs 79 |
| Mid | `s2` | −0.27 | 0.51 | 0.0135 | 24 vs 80 |
| Mid | `f2` | 0.79 | 0.81 | 0.0032 | 128 vs 79 |
| Mid | `e2` | −0.20 | 0.64 | 0.0112 | 48 vs 80 |
| Mid | `w2` | 0.35 | 0.79 | 0.0037 | 88 vs 79 |
| Mid | **`fw2`** | 0.60 | 0.84 | 0.0023 | 89 vs 80 |
| High | `a3` | 0.40 | 0.84 | 0.0019 | 74 vs 57 |
| High | `s3` | 0.44 | 0.76 | 0.0069 | 106 vs 57 |
| High | `f3` | 0.54 | 0.83 | 0.0022 | 87 vs 57 |
| High | `e3` | 0.54 | 0.75 | 0.0066 | 111 vs 56 |
| High | **`fw3`** | 0.51 | 0.86 | 0.0014 | 59 vs 57 |

`s1` and `e1` do not spout, so their maps overlap the experiment's on 1,248
cells only (window coverage 13.7 %, against about 6,200 for the others). Their
scores (CC −0.03 and 0.50, SSI 0.93 and 0.97) are not comparable and are left
out of the table.

### In what sense `fw` is the closest set

| Measure | Low flow | Mid flow | High flow |
|---|---|---|---|
| Wall-layer velocity | `fw` | `fw` | `fw` |
| Fountain median speed | none close; `a1` least far | `fw2` and `w2` | `fw3` |
| Fountain MSE and SSI | `a1` | `fw2` | `fw3` |
| Fountain CC | `a1` | `f2` | `f3`, `e3`, `fw3` within 0.03 |

- **Wall layer.** Friction 0.3 alone slows it from 9 to about 4 mm/s. Adhesion
  alone, on the baseline contacts, leaves 7 mm/s. Friction, adhesion and rolling
  resistance together give 0.3–0.5 mm/s. That is consistent with the balls
  rolling down the wall unless the rolling is resisted, but `w2` and `fw` differ
  in ball friction and wall friction as well as rolling friction, so the runs do
  not isolate it.
- **Fountain at mid and high flow.** `fw2` and `fw3` have the lowest error, the
  highest structural similarity and a median speed within 12 % and 3 % of the
  experiment's, where `f2` and `f3` run 1.5–1.6× too fast. On the map's pattern
  (CC) `f2` is ahead at mid flow and the sets are level at high flow.
- **Fountain at low flow.** `fw1` is worse than `a1` on every fountain score and
  3.5× too fast. No set gets the low-flow fountain speed right, so the wall
  terms do not explain that mismatch.

**Limits on "closest".** Only these sets were ranked, and each wall value was
run once, so a nearby value could do better and the sensitivity to each term is
unknown. The model window is 0.6 s, and `fw1` varied by 25 % inside it. The wall
pull is a substitute force, not a liquid-bridge model. The agreement on the wall
layer was the aim of adding the wall terms, so it is weaker evidence than the
fountain maps, which were not targeted.

**Next.** A sweep of the adhesion and the rolling friction around 5 ball weights
and 0.1 (not designed or submitted), and a look at `fw1` over the whole 3 s.

### Reproducing it

From this worktree; `$M` is the main checkout, which holds the raw recordings
(`experimental-data.nosync/`) and the venv. The experiment pipeline
(`src/experiment/`) and its results (`experimental-results/`) are on this branch
since 2026-12-06. Raw output is pulled as in `cases/README.md` on `main`.

```bash
.venv/bin/python src/post/piv_rig_score.py cases/PIV_rig_3d/fw1/aws_out --stage run_fw1_3s   # each run likewise
R=experimental-results/2026-11-15/model_expmatch
.venv/bin/python -m src.post.piv_rig_expmatch frames fw1 --exp-results experimental-results/2026-11-15 \
    --exp-raw ~/Downloads --out-frames $M/experimental-data.nosync/2026-11-15/model_frames --out-results $R
.venv/bin/python -m src.post.piv_rig_expmatch wall fw1 --out-results $R
matlab -batch "addpath('$PWD/src/post/matlab_shims'); addpath('$PWD/src/experiment/matlab'); run_piv_all([], 'Config', '$R/piv_config.csv', 'OutDir', '$R')"
.venv/bin/python -m src.post.piv_rig_expmatch compare --exp-results experimental-results/2026-11-15 --out-results $R
```

The maps (`<case>_S_mean.png`, `<case>_S_window_mean.csv`), `compare.csv`,
`wall_model.csv` and `piv_summary.csv` are in `$R`, outside git. The numbers
above are also in the two 2026-12-03 rows of `results/run_log.csv`. The absolute
heights and the slow-parcel surface came from scratch scripts that are not in
the repo.

## Carried over unchanged (not measured on the rig)

- C26 Table 1 contact values, whose steel column equals its YSZ column:
  kn 1000 N/m, kt factor 0.285, restitution 0.5, friction 0.1, damping
  factor 0.5. Steel-on-glass and steel-on-acrylic are not distinguished.
- TGS drag, NONE interpolation, gas-fraction floor 0.42.
- dt 1e-5 s (the CFL cap stays above it at all three flows), MFiX 23.2,
  3 s run, 300 frames at 2 ms, 4 ranks.
- Assumptions: pure N₂, 1 atm, normal PSD truncated at ±3σ, open outlet at
  the tube top, W = 1 run through MFiX's CGP path (identical to DEM physics
  at W = 1, and the same code path as the production decks).

## Measured but not modeled

- **N3:** the plug outer diameter sets the ledge above, which is left out.
- **F4–F7:** the angle is superseded by 60° exact. They still serve as a check:
  with F12 = 3.60 mm both marks imply a similar radial glass wall (0.95 and
  0.98 mm).
- **F9, F10:** lip outer diameter and lip height, both used only as a check on
  the vertical rim band.
- **F2, F3, T2, T4:** outside surfaces and fit.

## Code changes

| File | Change |
|---|---|
| `params/geometry.yaml` | new `bed_piv_rig`, `spouted_bed_piv_rig_3d`, `spouted_bed_piv_rig_3d_dem`; `spouted_bed_piv_rig_3d_dem_steel` (e 0.9, μ 0.3) |
| `params/particles.yaml`, `gases.yaml` | new `case_piv_rig_ss`, `n2_25C`, `slpm_reference_piv_rig`, `slpm_reference_piv_rig_air`; `short` label on the gases |
| `params/sweep_piv_rig.yaml` | new: r01–r03, W floor of 1 for this rig only; the `rotameter` block and q1–q3 at the converted flows; a1–a3 with compressed air; s1–s3 = a1–a3 with `dem_case: spouted_bed_piv_rig_3d_dem_steel` |
| `src/correlations.py` | `rotameter_standard_flow`, with a unit test against hand values |
| `src/make_case_c26.py` | `RIGS` table and `rig=` argument; rim pocket and glass bore; bed height from the measured wall; `ic_top_on_grid_row`; per-case `gas_case`, `slpm_reference` and `dem_case` (DEM block; recorded in the manifest) |
| `src/make_stl_c26_fullface.py` | optional `R_rim_m`, `y_rim_top_m` (pocket and step) and `R_glass_m`, `y_glass_cone_m` (glass bore and cone) |
| `src/run_C26_3d.py` | `--rig`; rig-specific output directory, run names and manifest labels; `--restart-from` to continue a finished run, optionally at a new flow; `--restart-unfinished` for a run that stopped before its end time |
| `params/piv_rig_acceptance.yaml` | new: the measured spouting limit, inlet and parcel health limits, and the smoke, r01–r03, q1–q3, a1–a3, s1–s3 and step-down criteria |
| `src/post/piv_rig_score.py` | new: fountain, d20, parcels, inlet health and the stage's outcome; reproduces the C26 review's values on its runs |
| `src/post/piv_c26.py` | `--bed-surface-max-speed` (speed-bounded bed surface for the map bottom, off by default; C26 output unchanged); output prefix from the manifest's rig; wall time series written; linear mm/s wall panel when there is no C26 target |
| `tests/test_piv_c26.py` | test of the speed-bounded surface and of the default being C26's |
| `cases/C26_3d/template_dem.mfx.j2` | comments by rig; `leq_it(1)`, written only when the rig sets it; contact-block comment names the `dem_case` block |
| `params/numerics.yaml` | new `spouted_bed_piv_rig_3d_numerics`: `leq_it_pressure: 200`, for this rig only |
| `tests/test_make_case_piv_rig.py` | new: 58 tests, including yaml against the CSVs and hand values, the sweep limit, the restart options and the s-row contact values |
| `tests/test_piv_rig_score.py` | new: 65 tests of the outcome and health rules |
| `data/piv_rig/` | copies of the two measurement sheets, with F12 = 3.60 mm and its derived rows updated |

## Checks done

- Full test suite: 409 passed.
- 1 ms dry run of r01 on the 23.2 image (`results/run_log.csv`): exit 0, no
  errors, 12,656 facets read and 0 ignored, source volume exactly dx³, one fluid
  cell in the source row with v_y = 67.82 m/s and no sideways velocity. Rows up
  to the step reach r = 27.2 mm; rows above it reach r = 25.2 mm. 27,028 parcels
  (59.64 g, −0.6 %), none lost over the 1 ms. Smallest cut cell 1.06 % of dx³.
- **A bug the dry run caught:** an earlier attempt seeded only 25,011 parcels
  (55.2 g). MFiX snaps the IC top to a grid row and counts parcels from the
  snapped volume, and 16.44 rows rounded down to 16. The builder now puts the
  top on a row and solves `ic_ep_s` for the charge (17 rows, 0.3183). The C26
  decks have the smaller opposite offset (27,765 seeded against 27,317, +1.6 %)
  and are left as they are.

## Open items

- **One independent check on the wall is still worth doing.** F12 is a sighted
  reading that moved 2.1 mm between attempts. Rest a 25.4 mm ball in the funnel
  and measure from a straightedge on the rim down to the top of the ball: this
  wall predicts about 11.8 mm.
- **The Particles sheet's bed prediction is superseded.** Its 31.4 mm assumes one
  cone from the orifice, which is 1.42 mm too wide above y = 14.25 mm. With the
  measured wall the same 60 g at 0.60 packing gives 33.2 mm.
- **Density** comes from a 0.01 g balance on 0.3 g total, and lands 4.4 %
  below nominal 304 SS. Resolution alone is a few percent.
- **Gas bypass.** The model sends all gas through the orifice. The sheet's
  radial plug clearance is 0.33 mm (aim 0.1–0.3) and the stem is 27 mm (fit
  note ≥ 33), so check that the plug seals.
- **Not adapted yet:** the PIV scoring in `src/post/` targets C26's digitized
  figures, so comparing against your rig's PIV needs your data and a new
  target definition.
- **Next step:** read the rig's fountain height at readings 24, 26.5 and 30
  (rim and tube marks are enough; see the three questions under "3 s results
  (q1–q3, r03_leq200)") and compare with the bounded p99 and above-rim columns.
  Decide whether to extend the step-down by 1 s (see "Step-down result") and
  which surface definition the rig comparison uses (the bounded one is the only
  usable one above 26 slpm). If the rig's fountain is much lower than the
  model's, run q1 and q3 with other drag closures (`--drag-type` is not on this
  branch yet) or a higher `des_epg_clip`. None of the scores landed near a
  threshold, so the smoke rerun with the raised sweep limit is not needed.
