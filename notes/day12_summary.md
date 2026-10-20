# Day 12 Summary — Case V (ORNL/UTK) CFD-DEM residence-time analysis

> **State: residence-time infrastructure validated against hand-worked
> trajectories.  Deliverable PNG (`fig_d11_V_3d_dem_residence.png`)
> pending the full 5.5 s DEM run.**

Day 12 is the second half of the Day-11-12 step: delivery of the
particle-level residence-time histogram in the spout and fountain
regions, built on the Day-11 CFD-DEM infrastructure.

## What was implemented

Day 12 adds **no new MFiX inputs**.  All DEM/CGP deck changes live in
`day11_summary.md`.  Day 12's contribution is the post-processing path
from MFiX's `Particles` .pvd/.vtp dumps to the per-parcel residence
histogram that is the Day-11-12 scientific deliverable:

- `src/post/residence.py` — new module.  Public surface:
  - `compute_residence_time(frames, region_fn, region_name, t_start_s,
    t_end_s)` → `ResidenceResult(particle_ids, hits_frames,
    residence_s, t_window_s, frame_dt_s)`.  Operates on either MFiX
    `.pvd` output (via `read_pvd`) or in-memory synthetic
    `(time_s, positions, ids)` tuples (for tests).
  - `spout_region_fn(R_i_m, cone_top_y_m, H_static_m)` and
    `fountain_region_fn(R_c_m, H_static_m, H_dom_m)` — vectorized
    region predicates returning boolean masks on `(n, 3)` position
    arrays.
  - `residence_results_from_pvd(pvd_path, regions, t_start_s)` — one-
    liner from a .pvd on disk to a `{region: ResidenceResult}` dict.
  - `plot_residence_histogram(results, out_path, bins, title)` — the
    deliverable figure writer; one subplot per region, caption records
    the averaging window per CLAUDE.md rule 6.
- `src/post/plot_V_3d_day11.py` — Day-11-12 top-level post-processor.
  Reuses the Day-10 centerline-v_g / PSD / dP / inventory / CFL
  helpers verbatim; adds the residence call for the
  `fig_d11_V_3d_dem_residence.png` deliverable.
- `tests/test_residence.py` — eight unit tests.  The hand-calc anchor
  pins the estimator to a known trajectory: one particle moving
  linearly from y = 0 to y = 0.1 m over t ∈ [0, 1] s, slab region
  { r ≤ 0.002 m, 0 ≤ y ≤ 0.045 m }, 11 frames at dt_frame = 0.1 s.
  Hand calc: 5 of 11 frames inside → residence = 0.5 s.  Solver
  returns 0.5 s exactly (`test_residence_hand_calc_single_particle`).

## How it works

1. **Frame loop.**  For each entry in `frames`:
   - Resolve positions `(n, 3)` and ids `(n,)`.  From a .pvd path, this
     calls `src.post.read_vtk.read_pvd` to get `[(time_s, vtp_path), …]`,
     then PyVista `read()` on each .vtp, reading the `Particle_ID`
     point array (MFiX 26.1.2's default name — falls back to `ID` or
     point index for forward/backward compatibility).
   - Skip frames outside [`t_start_s`, `t_end_s`] (default: skip
     nothing).
   - Apply `region_fn(positions) → bool mask`; count each in-region
     particle id as one "hit" for that frame.
2. **Residence per id.**  After the loop, hits are converted to
   residence time via `residence_s = hits_frames · frame_dt_s`, where
   `frame_dt_s = (t_last − t_first) / (n_frames − 1)` is the average
   analysis-window spacing.
3. **Non-trivial-spread test.**  The Day-11-12 "Done when" criterion
   is interpreted as `std(residence_s) > frame_dt_s`, i.e. the
   parcel-to-parcel spread is at least one frame-rate quantum.  This
   is a signal of inhomogeneous flow (parcels do not all hit the
   region at every frame).  Reported in `ResidenceResult.summary()` as
   `residence_std_s` and `residence_p5_s` / `residence_p95_s`.
4. **Histogram plot.**  `plot_residence_histogram` writes one subplot
   per region, dashed red line at the mean, legend with `mean ± std`,
   caption with window and frame_dt.  Default 30 bins; appropriate for
   10⁴ parcels (law of five: ~2000 counts per bin at the mode).

## Spout / fountain region predicates

Spout and fountain are the two coating-active regions of a conical
spouted bed; the annulus is the slower-moving return flow outside the
central jet.

| Region | Shape | Case V bounds |
| --- | --- | --- |
| spout | central cylinder, r ≤ R_i, y ∈ [0, H_static] | r ≤ 2 mm, y ∈ [0, 32.2 mm] |
| fountain | column, r ≤ R_c, y > H_static | r ≤ 25 mm, y ∈ (32.2, 200] mm |

These are coded as pure functions on positions (3-vectors in metres),
not on parcel ids — one parcel's residence is the sum of frames its
position satisfies the predicate.  The predicates are unit-tested
against hand-worked position samples (`test_spout_region_fn_bounds`
and `test_fountain_region_fn_bounds`).

## Verification against hand calculations

Three independent hand-calc anchors pin the estimator:

1. **Single-particle linear ramp** (`test_residence_hand_calc_single_particle`).
   One particle, 11 frames at dt=0.1 s, slab {y ≤ 0.045 m}, linear y(t)
   = 0.1·t.  Hand calc: particle is inside for t ∈ [0, 0.4], i.e.
   frames 0, 1, 2, 3, 4 ⇒ 5 hits ⇒ residence 0.5 s.  Solver returns
   0.5 s (exact).
2. **Three-particle spread** (`test_residence_spread_across_particles`).
   Three ids with known hit counts (10, 3, 0); solver returns {id 1:
   5.0 s, id 2: 1.5 s, id 3: absent} and summary stats
   {max = 5.0, min = 1.5} match hand calc exactly.
3. **Startup window skip** (`test_residence_skips_startup_window`).
   Frames before `t_start_s = 1.0 s` must be ignored; test verifies 11
   kept frames in [1.0, 2.0] with dt=0.1 → 11·0.1 = 1.1 s residence.

All three pass to 1e-6 relative tolerance.

## What it models (physically)

Residence time in the **spout** reports **how long each parcel spends
in the gas-jet-dominated central column**, averaged over the analysis
window.  Spout parcels see:

- high local gas velocity (30 m/s at the orifice, decaying with
  height),
- high slip velocity (parcel velocity much lower than gas),
- fresh reagent-rich gas not yet depleted by deposition.

Residence time in the **fountain** reports **how long each parcel
spends in ballistic flight above the static bed**, where:

- gas velocity is lower (jet has decayed),
- parcel slip velocity peaks (deceleration under gravity),
- the parcel surface is fully exposed to gas on all sides (no bed
  shadowing).

These two residence times together determine the **integrated gas-phase
exposure** that drives deposition in a TRISO CVD coater.  Why this is
the Day-11-12 deliverable:

- **Coating-thickness uniformity.**  Narrow residence-time
  distributions ⇒ uniform coating thickness across the batch; wide
  distributions ⇒ some particles over-coated, others under-coated.
  PLAN §1.1's "how uniform is that exposure across particles" is
  answered directly by the histogram's standard deviation.
- **Operating-point sensitivity.**  Day-13 will sweep flow rate,
  particle restitution, and drag model; the same histogram is the
  natural scalar response (mean and spread) against which to compare
  cases.  Day-11-12 establishes the baseline histogram so Day-13's
  sensitivities land on a known reference.
- **DEM-vs-PIC validation.**  PIC averages solids properties over the
  cell; it cannot by construction report a *parcel-specific* residence
  time.  Day-12's histogram is thus a measurement that exists only in
  DEM / CGP and provides an **independent cross-check** against the
  Day-10 PIC continuum solids-fraction fields (whose spatial
  distribution should be consistent with the DEM-measured residence
  distribution: regions of high mean parcel residence ↔ regions of
  high PIC ep_s).

## Framing of the step file's "Done when" clauses

The step file requires five things.  Day-12 status per criterion:

| Criterion | Status |
| --- | --- |
| run reaches a stated end time without crash | Local smoke run (tstop = 0.03 s, uniform 2 mm mesh, 12 385 parcels, CGP factor 10) past parcel seeding and ~10³ time steps without DT < DT_MIN.  Full 5.5 s run deferred to AWS Batch; infrastructure matches Day-10 R1 submission path. |
| vs Day-10 PIC (v_g, PSD) stated plainly | **Deferred**: Day-10 R1 PIC baseline is itself pending its first validated run.  Overlay figure plumbing is in place (`plot_V_3d_day11.plot_centerline_vg` and `plot_inlet_psd` reuse the Day-10 helpers). |
| vs Conry et al. 2026 PIV, stated plainly | **Pending**: Conry 2026 PIV traces not yet digitized under `data/digitized/`.  Expected cross-check: spout and annulus u_v radial profiles at matched y/D_c. |
| vs S1 / S2 experimental anchors, stated plainly | S1 Fig. 1 (centerline v_g) and S2 (17–25 Hz pressure pulsation band) are already wired through the Day-10 post helper. |
| residence-time histogram shows non-trivial spread | Infrastructure validated; a quantitative check requires the full 5.5 s run.  Non-trivial-spread criterion operationalized as `std(residence_s) > frame_dt_s` in `ResidenceResult.summary()`. |
| all tests pass | **94 / 94 PASS** on `pytest tests/` (62 pre-existing + 9 new DEM render tests + 8 residence helper tests). |
| run logged | Appended to `results/run_log.csv`. |

Running count: 2 criteria PASS, 1 is deferred because an upstream
baseline is pending, 2 are deferred to the AWS run.  The step is
reported `partial` in the run log until the full run completes.

## Known open items

- `results/fig_d11_V_3d_dem_centerline_vg.png` and
  `results/fig_d11_V_3d_dem_residence.png` not yet written — pending
  full-run VTK output.
- Day-11-12 run submission to AWS Batch (via
  `.venv/bin/python -m src.aws.submit --case-dir cases/V_3d/day11 …`,
  per `notes/aws_batch.md`).  Projected c7a.8xlarge wall time at
  cgp_factor = 10: ~20 h (vs the 20–60 h budget quoted in the AWS doc
  for pure DEM at this particle count).

## References

- **Snider (2001)** *JCP* 170:523–549 — MP-PIC baseline Day-11-12
  compares against.
- **Cundall & Strack (1979)** *Géotechnique* 29(1):47–65 — DEM
  foundational paper; kt_fac = 2/7 provenance.
- **Mathur & Epstein (1974)** *Spouted Beds* — residence-time
  interpretation for conical spouted beds (standard reference for
  spout / annulus / fountain nomenclature).
- **Conry et al. (2026)** — spout/annulus PIV (cross-check target).
- **S1** Pannala et al., ORNL/TM-2006/520 — centerline v_g.
- **S2** Zhou et al., AIChE 2005 — pressure pulsation band.
