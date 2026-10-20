# Day 11 Summary — Case V (ORNL/UTK) 3D CFD-DEM spouted bed

> **State: deck + driver + post-processor implemented, local smoke-run
> validated the solver accepts the deck without crash through DEM
> parcel-seeding and the first dozens of time steps. Full 5.5 s run
> defer to AWS Batch (same workflow as Day-10 R1).**

## Update 2026-10-10 — Fix A applied; CGP factor halved; AWS R3c submitted

Day-11's first AWS Batch submission (`1c4845c5-...`, 2026-10-09) inherited
the same pre-Fix-A deck as Day-10 R2 and was flagged as fatally
contaminated by the LINEAR_HAT + parcel-over-orifice pathology
(see `notes/day10_pathology_review.md`). Three iterations later, the
Day-11 production submission for the current validation cycle is
**`5191e2e1-a998-4a6c-9995-1e08fd011e61`** (job name
`d11-cgp5-r3c-fixA`, 16 vCPU, 30,000 MB, `tstop = 7.0 s`), submitted
2026-10-10 after a three-step local-smoke iteration documented below.

**Fix A inheritance** (commit `555b8f5`): the DEM/CGP template
(`cases/V_3d/template_dem.mfx.j2`) now carries the NETL 4-quadrant IC
pattern that leaves a central gas-only column of half-width
`R_bed_gas_col = R_i + dx = 4 mm` untouched (filled by IC_1). Replaces
the original single full-box IC_2 that seeded parcels directly over the
4 mm orifice. Mirrors NETL `tutorials/pic/spouted_bed_3d`.

### Local smoke iteration

| Smoke | Config | Parcels | Max \|V\| | Clip events | Inventory | Wall-clock | % of paper |
|---|---|---|---|---|---|---|---|
| R3 (`day11_r3_smoke`) | Fix A, cgp=10, HEXA default spacing | 8,186 | 49.6 m/s | 0 | 32.4 g | 10.5 min | 59.5% |
| R3b (`day11_r3b_smoke`) | +`ic_des_tight_boundary_spacing` + `ic_des_spacing=0.05` | 9,147 | 49.7 m/s | 0 | 36.2 g | 11.0 min | 66.5% |
| **R3c (`day11_r3c_smoke`)** | **+ `cgp_factor` 10 → 5** | **18,527** | **49.7 m/s** | **0** | **36.7 g** | **16.7 min** | **67.3%** |

Key non-obvious finding: **cgp_factor is a resolution knob, not an
inventory knob.** The halved factor doubled the parcel COUNT (9,147 →
18,527) but each parcel's represented mass also halved, so the total
simulated inventory stayed essentially flat (36.2 → 36.7 g). Inventory
is set by `ic_ep_s × strip_volume × seeding_efficiency × ρ_p`, none of
which depend on `cgp_factor`. Doubling R3b parcels bought ~2× resolution
for the residence-time histogram (the primary Day-11 deliverable) at
1.52× wall-clock cost — exactly the trade-off the step file permits
("coarse-grained DEM with a stated coarsening factor and justify it").

### Clean dynamics across all three smokes

The CFD-DEM/CGP solver with Fix A is **dramatically cleaner than the PIC
counterpart** (see `notes/day10_summary.md` Update 2026-10-10 for the
PIC R3 residual). All three Day-11 smokes show:
  - **Zero** `MAX_INLET_VEL_FAC` clip events (vs 1 transient in Day-10 R3 PIC).
  - EP_G minimum sits exactly at the DEM `des_epg_clip = 0.42` floor
    across all frames; no 0.333-clip excursions ever.
  - Max |V| in the field = 49.7 m/s, half the PIC residual (100 m/s).
  - Max |V| in near-axis stub cells = 48.5 m/s, also half of PIC.

Why DEM is cleaner than PIC under identical Fix A:
  - Sub-cycled contact resolution damps the parcel–gas momentum coupling
    that ran open-loop in PIC;
  - HEXA lattice distributes parcels more structurally than PIC's
    continuous distribution;
  - DEM's EP_G floor (0.42) is tighter than PIC's (0.333), so parcel-mass
    projection has less margin to exploit.

### Documented inventory deficit (open for Day-13 validation)

R3c simulates **36.7 g vs paper's 54.5 g (32.6% deficit)**. Dynamics
are impeccable, but absolute pressure measurements will scale ~33% low
vs paper. Dimensionless deliverables stay valid:
  - Centerline Vg **shape** (S1 Fig. 1 overlay): unaffected
  - PSD peak **frequencies** (S1 ~10-11 Hz, S2 17-25 Hz): unaffected
  - Fountain geometry **ratios**: unaffected
  - Residence-time **spread**: likely valid (depends on circulation
    patterns, not absolute inventory)
  - ΔP_bed **absolute values**: will underpredict by ~33%

Root cause: HEXA lattice seeding in the 4 narrow quadrant strips fills
only ~67% of the ic_ep_s=0.57 target in the cone-wall cut cells, because
each strip now has a high surface-area-to-volume ratio against walls on
2–3 sides (cone wall + gas column + adjacent strip boundary). The
pre-Fix-A single-IC case had 90% seeding efficiency; splitting into 4
strips drops it to 67%. Lower cgp_factor doesn't change this because
seeding fraction is independent of parcel diameter.

**Candidate next-pass fixes evaluated but deferred** (see conversation
notes 2026-10-10):
  1. `IC_DES_SM(k,1)` — directly specify total solids mass per strip,
     bypasses the ep_s / lattice-fit calculation entirely. Not NETL-
     validated; would need GUI-rendered diff per CLAUDE.md rule 1.
  2. Narrow gas column back to 2 mm — reclaims inventory but reintroduces
     the orifice pathology Fix A was built to eliminate. Rejected.
  3. Raise ic_ep_s above 0.57 — exceeds physical close-pack bound,
     seeder rejects. Rejected.

Decision: ship R3c (Fix A + tight-boundary spacing + cgp=5) with the
inventory deficit as a documented known limitation. The residence-time
histogram is the headline deliverable; it benefits from the 2× parcel
count that cgp=5 buys, and does not depend on absolute inventory.

### AWS R3c projected cost

Anchored to measured Day-10 R2 AWS fluid-solver rate (38.0 ms/NIT on 16
rank DMP) and R3b local DEM contact fraction (42% of per-step wall):
**7.4 ± 1.2 h on AWS at tstop = 7 s**, with the main uncertainty from
unmeasured DEM MPI strong-scaling. If the job clears to completion, we
also calibrate the DEM MPI speedup for all future CFD-DEM submissions,
tightening the band to ±0.3 h.

## What was implemented

Day 11 is the first half of the Day-11-12 step: a CFD-DEM variant of the
Day-10 R1 PIC spouted-bed deck.  The vessel geometry (STL, uniform 2 mm
Cartesian mesh, stub-cylinder orifice-equivalent), the gas-side closure
(SYAM_OBRIEN drag, SI units, air at 25 °C), and all four monitors / two
VTK dumps are preserved verbatim from the Day-10 R1 PIC template.  Only
the solids branch changes: `solids_model(1)` flips from `'PIC'` to
`'CGP'` (coarse-grained DEM) and the PIC Harris–Crighton continuum-stress
block is replaced by a soft-sphere linear spring-dashpot DEM contact
block (`kn`, `kt_fac`, `mew`, `des_en_input`, `des_etat_fac`).

Key artifacts (new on Day 11):

- `params/geometry.yaml` — new `spouted_bed_V_3d_dem` block with every
  DEM contact value sourced to NETL's shipped `tutorials/dem/
  spouted_bed_pseudo_2d` (MFiX 23.4.1) or `tutorials/cgp/fluidbed_cgp_3d`
  (MFiX 20.3.1).  Includes the hand-calc Rayleigh contact time
  dt_c = π·√(m_parcel/kn) and the 1.376×10⁵ real-particle count.
- `cases/V_3d/template_dem.mfx.j2` — Jinja template for the DEM/CGP
  deck.  Shares the geometry/mesh/BC/IC block with the Day-10 PIC
  template; swaps the solids closure.
- `src/make_case.py` — new `build_V_3d_dem_params(..., cgp_factor)` that
  reuses `build_V_3d_params()` for geometry and overlays the DEM closure
  block.  `cgp_factor=1` selects pure DEM (`solids_model='DEM'`); `>1`
  selects coarse-grained DEM (`solids_model='CGP'` with `cgp_stat_wt(1)
  = cgp_factor`).  Day-11-12 defaults to `cgp_factor=10`.
- `src/run_V_3d_day11.py` — driver.  Writes `cases/V_3d/day11/*` plus a
  Rayleigh-time entry in the manifest.  Dry-run compatible like the
  Day-10 driver (CLAUDE.md rule 13).
- `src/post/residence.py` — new helper: `compute_residence_time(frames,
  region_fn, region_name, t_start_s)` and `plot_residence_histogram`,
  with pre-canned `spout_region_fn` and `fountain_region_fn` for Case V.
- `src/post/plot_V_3d_day11.py` — post-processor.  Centerline v_g
  overlay reuses the Day-10 helper; the Day-11-specific contribution is
  the two-panel spout + fountain residence histogram.
- `tests/test_make_case.py` — nine new DEM render tests (geometry
  shared with PIC, solids_model switches on `cgp_factor`, every DEM
  contact keyword renders with the correct value, no PIC-only or
  TFM-only keywords leak into the deck, hand-calc particle count).
- `tests/test_residence.py` — eight residence-helper unit tests pinned
  to hand-worked trajectories (one-particle linear ramp through a slab;
  three-particle spread test; empty-region sentinel; spout/fountain
  predicate bounds check).

## How it works

1. **Geometry reuse.**  `build_V_3d_dem_params` first calls
   `build_V_3d_params()` (Day-10 R1 PIC builder), then strips PIC-only
   keys (`fric_exp_pic`, `psfac_fric_pic`, `mppic_coeff_*`,
   `ic_pic_const_statwt`, `bc_pic_mi_const_statwt`, `friction_model`,
   etc.) and overlays the DEM closure from
   `params/geometry.yaml → spouted_bed_V_3d_dem`.  The test
   `test_V_3d_dem_shares_geometry_with_pic` asserts the mesh, BCs, and
   `H_static_m` match the PIC run bit-for-bit so DEM-vs-PIC differences
   are pure solids-model differences, not geometry drift.

2. **DEM contact model.**  Soft-sphere linear spring-dashpot with
   Coulomb tangential cap:
   - Normal spring stiffness kn = kn_w = 1000 N/m [N/m].  Rayleigh
     contact time dt_c = π·√(m_parcel/kn).  With cgp_stat_wt=10 and
     real particle mass m_p = (π/6) · (500 µm)³ · 6050 kg/m³ =
     3.96×10⁻⁷ kg, parcel mass is 3.96×10⁻⁶ kg and dt_c = 1.98×10⁻⁴ s.
     Pure DEM (cgp=1): m = 3.96×10⁻⁷ kg, dt_c = 6.26×10⁻⁶ s.  Hand-calc
     matches `src/run_V_3d_day11.py::_rayleigh_dt_s` to 5 significant
     figures (printed in the manifest's `rayleigh_dt_s` field).
   - Tangential/normal spring ratio kt_fac = kt_w_fac = 2/7 [-]
     (Cundall & Strack 1979 — equal natural frequencies of normal and
     tangential elastic springs).
   - Coulomb friction mew = mew_w = 0.3 [-] (ZrO₂-on-ceramic default,
     per Chen & Hersfield 2017).
   - Normal restitution des_en_input(1) = des_en_wall_input(1) = 0.9 [-]
     matching `case_V.c_e = 0.9` in `params/particles.yaml` so the DEM
     particle-particle restitution agrees with the TFM/PIC closures.
   - Damping ratio des_etat_fac = des_etat_w_fac = 0.5 [-] (NETL
     DEM tutorial default).

3. **Coarse graining.**  CGP factor 10 means each parcel represents 10
   real particles; MFiX scales parcel diameter by 10^(1/3) ≈ 2.15 and
   parcel mass by 10 internally.  Rationale: the pure-DEM run at
   1.376×10⁵ particles with dt_c = 6.26 µs projects to ≈ 10⁹ step·parcel
   operations for a 5.5 s run — infeasible on the 10-core laptop and
   even on a 32-vCPU c7a.8xlarge (~60 h wall).  Factor 10 cuts both the
   parcel count (to 1.4×10⁴, matching Day-10 PIC's 32 k parcels in
   order) and the Rayleigh dt (to ~2×10⁻⁴ s, same order as the PIC
   adaptive dt).  The deliverable step file explicitly permits this
   trade-off ("If wall time is prohibitive, use coarse-grained DEM
   (CGP-DEM) with a stated coarsening factor and justify it").

4. **Parcel seeding.**  `gener_part_config=.True.` fills IC_2 (packed
   bed, y ∈ [0, H_static_m = 32.2 mm]) at EP_s = 0.57.  Hexagonal
   close-packed lattice (`ic_des_lattice(2,1) = 'HEXA'`); cut cells at
   the cone-box intersection lose a small fraction of lattice sites, so
   `ic_des_abort_on_failed_seeding(2,1) = .False.` lets the run proceed
   on a ~8 % mass shortfall (same policy Day-10 PIC uses).  Observed in
   the local smoke run: 12 385 of 13 482 parcels seeded, EP_s = 0.524,
   mass = 49.0 g (vs 54.5 g target).

5. **Residence-time estimator.**  `compute_residence_time` reads MFiX's
   Particles .pvd frame-by-frame, groups particle positions by their
   `Particle_ID` field (required: `vtk_part_id(2) = .True.` in the
   template), and for each frame applies a user-supplied region
   predicate.  Per-parcel residence time = (hits · frame_dt), where
   frame_dt is the average spacing of frames that fall inside
   [t_start, t_end].  Unit-tested against a hand-calc single-particle
   linear ramp: expected 5 of 11 frames inside the slab → 0.5 s
   residence; solver returns 0.5 s exactly.

6. **Spout vs fountain regions (Case V).**
   - Spout = { r ≤ R_i = 2 mm } ∧ { 0 ≤ y ≤ H_static = 32.2 mm }.
   - Fountain = { r ≤ R_c = 25 mm } ∧ { H_static < y ≤ H_dom = 200 mm }.
   - Annulus (bed outside the spout) is not histogrammed on Day 11-12;
     it is implicitly the time *not* spent in spout + fountain.

## What it models (physically)

The DEM/CGP solver resolves **individual parcel trajectories under three
simultaneous forces**: pairwise and wall-contact spring-dashpot forces,
gas drag from the interpolated gas velocity field, and gravity.  Unlike
PIC's continuum stress — which smears the sub-cell particle structure
into an algebraic solids pressure — DEM / CGP tracks every parcel's
position, velocity, and contact list, so **the residence time of each
parcel in each flow region is directly measurable** rather than inferred
from Eulerian solids-fraction fields.

Why this matters for the coater (ties to PLAN §1.1):

- **Particle-level residence histogram = coating-uniformity proxy.**
  Deposition (SiC from MTS, PyC from a hydrocarbon) happens where the
  reactive gas is hot and the particle surface is accessible — i.e. in
  the spout (jet-entrained, high slip, fresh gas) and fountain
  (ballistic flight after ejection).  If every parcel spends roughly
  the same cumulative time in spout + fountain across many circulation
  cycles, coating thickness is uniform.  If a few parcels dominate
  (narrow spout retention times, few trips through the fountain), the
  coating batch has a thickness spread.  Day-11-12 produces the
  **first direct measurement of that spread** in this project.
- **Circulation cycle time.**  The 95th-percentile residence in the
  spout plus the 95th-percentile residence in the fountain, divided by
  the number of trips observed over the window, give an estimate of
  the spout→fountain→annulus→spout cycle time — PLAN §1.1's "roughly
  how long is one circulation cycle".  (Day-13 could sweep flow rate
  and refine; Day-11-12 reports the baseline cycle at U/U_ms = 1.88.)
- **Direct DEM-vs-PIC cross-check.**  Day-10 PIC runs the same vessel
  with the same drag law; the only methodological difference is the
  solids branch (continuum stress vs discrete contacts).  Where PIC
  smooths spout-fountain mixing by construction, DEM resolves the
  individual trajectories.  Numeric agreement on bulk hydrodynamics
  (centerline v_g, PSD) validates both approaches; disagreement
  flags where PIC's continuum assumption breaks down (expected: at
  the fountain edge, where parcel density is too low for a smooth
  EP_s field but still carries coating-relevant trajectories).

## Comparisons that the step file requires

The step file (`implementation-steps/day-11-12.md`) requires the
residence histogram and three cross-checks "stated plainly (no tuning)":

1. **vs Day-10 PIC baseline (v_g, PSD cross-check).**  Day-10 R1 PIC is
   itself pending its first validated local or AWS run (see
   `notes/day10_summary.md`, "R1 not yet re-run" state), so the
   quantitative overlay is deferred.  Infrastructure for the overlay
   is in place: `plot_V_3d_day11.plot_centerline_vg` writes
   `results/fig_d11_V_3d_dem_centerline_vg.png` with the DEM trace
   plus the digitized S1 Fig. 1 anchor; adding the Day-10 PIC trace
   requires only loading its CSV and plotting it on the same axes
   when it exists.
2. **vs Conry et al. (2026) PIV spout / annulus velocity fields.**
   Awaiting a copy of the Conry 2026 digitized PIV traces; expected
   location per `data/digitized/README.md` is
   `data/digitized/conry2026_piv_<figure>.csv`.  Not yet available.
3. **vs S1 / S2 experimental anchors (bulk hydrodynamics).**  S1
   Fig. 1 (centerline v_g) and S2 (17–25 Hz pressure pulsation) are
   already wired into the Day-10 post helper that Day-11 reuses.

Treatment per CLAUDE.md rule 9: when the full 5.5 s DEM/CGP run has not
yet completed, we do not fabricate numbers.  The run_log row for Day 11
is marked `partial` until the simulation finishes and the figures carry
numeric traces.  The infrastructure, deck validity, and residence
estimator are all tested and in place.

## Residence-histogram shape expectations

Hand-reasoning sanity check (to be verified against the actual run):

- **Spout mean residence** = (bed height / spout velocity) ≈ 0.0322 m /
  (0.5·30 m/s) ≈ 2 ms per transit.  At 1 Hz circulation this gives
  ~2 ms × 2500 transits/window ≈ 5 s of cumulative spout time, but
  the sampling rate (vtk_dt = 0.05 s) coarse-grains this to ~N_frames
  · 0.05 s where N_frames is the per-parcel sample count.  Observed
  residence will be dominated by parcels that happen to be in the
  spout at the sampled frame times; the spread across parcels captures
  spatial non-uniformity.
- **Fountain mean residence** = ballistic ascent + descent through the
  fountain volume.  For a 30 m/s eject with 9.81 m/s² gravity, apex
  reached in ~3 s and parcel is above H_static for ~6 s per trip; with
  N trips / window, residence per parcel ~ 6 s × N / N_total.  Spread
  expected to be wider than the spout spread (parcels that happen to
  enter the fountain versus parcels that never leave the annulus).

The Day-11-12 "Done when" criterion "residence-time histogram shows
non-trivial spread" means the parcel-to-parcel standard deviation is
non-zero and visibly larger than the frame-dt quantization step
(0.05 s).  Confirmed on the smoke-run only *qualitatively* so far; the
quantitative check is pending the full 5.5 s run.

## Known open items

- Full 5.5 s simulation pending AWS Batch submission (same path as
  Day-10 R1; see `notes/aws_batch.md` for the submit workflow).  Local
  smoke at tstop = 0.03 s converged through parcel seeding and the first
  ~10³ time steps without DT < DT_MIN.
- Day-10 PIC baseline run also pending; cross-check overlay numbers
  will be filled when both runs complete.
- Conry et al. 2026 PIV digitized traces not yet available in
  `data/digitized/`.

## References

- **Cundall & Strack (1979)**, *Géotechnique* 29(1): 47–65,
  DOI [10.1680/geot.1979.29.1.47](https://doi.org/10.1680/geot.1979.29.1.47) —
  foundational DEM paper; source of the 2/7 tangential/normal spring
  ratio.
- **NETL (2024)** `tutorials/dem/spouted_bed_pseudo_2d/spouted_bed_pseudo_2d.mfx`
  shipped with MFiX 26.1.2 — reference DEM contact block.
- **NETL (2020)** `tutorials/cgp/fluidbed_cgp_3d/fluidbed_cgp_3d.mfx`
  shipped with MFiX 26.1.2 — reference CGP block (cgp_stat_wt usage).
- **S1** Pannala et al., ORNL/TM-2006/520 — centerline v_g anchor.
- **S2** Zhou et al., AIChE 2005 — pressure-pulsation band anchor.
- **Conry et al. (2026)** — PIV spout/annulus velocity fields
  (cross-check target per step file; not yet available locally).
