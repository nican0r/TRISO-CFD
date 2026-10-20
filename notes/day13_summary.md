# Day 13 Summary — Case D parametric sweep on the ORNL/UTK coater

> **State: 12 case directories materialized under `cases/D_sweep13/`
> (baseline + 11 OFAT variants), submission script generated, AWS Batch
> array dry-run succeeded. Runs NOT yet submitted (per user instruction:
> "setup the aws jobs but don't run them yet"). Centerline v_g, ΔP and
> PSD fan plots deferred until the sweep returns.**

## What was implemented

Day 13 is the Case-D parametric study of the ORNL/UTK spouted-bed coater
on the same vessel geometry as the Day-10 PIC validation run (`cases/V_3d
/day10`). The sweep is **one-at-a-time (OFAT)** off that baseline across
the five axes called out in `implementation-steps/day-13.md`: flow rate
(`U/U_ms`), gas composition and temperature, particle density, drag
model, and the PIC parcel–parcel damping coefficient. Twelve runs (one
baseline + eleven axis perturbations) are prepared for execution on AWS
Batch; the local repo now has every artefact needed to launch and
post-process them.

Artifacts added on Day 13:

- `params/sweep_V_3d.yaml` — new. Enumerates each axis's values plus the
  Day-10 baseline point in a single YAML tree. `U_ms = 0.1019 m/s` and
  `D_c/D_i = 12.5` are copied from `geometry.yaml.operating_point_V` so
  the OFAT flow axis stays consistent with the S2-anchored operating
  point.
- `params/gases.yaml` — new entries `ar_1300C` and `ar_h2_1300C` at
  `T = 1573.15 K` (= 1300 °C). The step calls for "Ar at coating T
  (~1573 K)", which differs from the pre-existing `ar_1400C` entry
  (1673.15 K); both are retained so the Day-1 terminal-velocity sweep
  stays reproducible.
- `src/make_case.py` — `build_V_3d_params()` grew a `gas_case` kwarg
  (default `air_25C`, preserves Day-10 behaviour). Nothing else about
  the Day-10 R1 PIC deck changed.
- `src/run_V_3d_day13.py` — new driver. Reads `sweep_V_3d.yaml`,
  materializes one case directory per sweep row (`case_00` …
  `case_11`), each containing `V_3d_sweep.mfx`, `geometry_0001.stl`
  (copied from the Day-10 shell — identical geometry across all cases),
  `manifest.json`, and `run.sh`. Also writes a sweep-level
  `cases/D_sweep13/manifest.json` and a ready-to-launch
  `cases/D_sweep13/submit.sh`.
- `src/post/plot_V_3d_day13.py` — new post-processor. Produces three fan
  plots per axis (ΔP, inlet-PSD peak, mid-bed centerline v_g) under
  `results/fig_d13_D_sweep_{dP,psd,vg}_axis-<name>.png`, plus a
  `fig_d13_D_sweep_summary.csv` with the per-case metrics. Tolerant of
  missing monitor files so partial sweeps still plot.
- `tests/test_run_V_3d_day13.py` — nine unit tests on the sweep
  enumeration (12 cases, baseline-at-00, OFAT invariant, every axis
  populated, correct value coverage, dry-run manifest shape).
- `cases/D_sweep13/` — twelve case directories plus the sweep manifest
  and `submit.sh`.

## How it works

1. **Baseline freeze.** `cases/D_sweep13/case_00/` is a byte-for-byte
   replica of the Day-10 PIC run at `U_in = 30 m/s` (= 1.9 × U_ms), air
   at 25 °C, ZrO₂ at 6050 kg/m³, SYAM_OBRIEN drag, `mppic_coeff_en1 =
   0.85` (NETL default). Every other sweep case starts from the same
   `build_V_3d_params()` call and perturbs exactly one knob — enforced
   by `test_sweep_is_ofat`.

2. **Axis expansion.** `_enumerate_sweep()` reads
   `params/sweep_V_3d.yaml` and builds a `SweepCase` dataclass for each
   non-baseline point:
     * Flow axis: U/U_ms ∈ {1.1, 1.3, 1.5, 1.7} (baseline covers 1.9).
       Orifice jet velocity scales linearly:
       `U_in [m/s] = (U/U_ms) × U_ms × (D_c/D_i)² = (U/U_ms) × 15.92`.
     * Gas axis: `ar_20C` (Ar at ambient), `ar_1300C` (Ar at coating T),
       `ar_h2_1300C` (Ar/H₂ 50/50 at coating T). Properties pulled from
       Cantera gri30 via `src/gasprops.py` — the hot Ar case lands at
       `ρ_g = 0.310 kg/m³`, `µ_g = 7.48×10⁻⁵ Pa·s` (vs air at 25 °C:
       1.179 kg/m³, 1.85×10⁻⁵ Pa·s): roughly 4× lighter and 4×
       more viscous, which shifts both drag and spout momentum.
     * Density axis: UO₂ at 10 800 kg/m³ (vs ZrO₂ 6050).
     * Drag axis: `GIDASPOW_BLEND` (vs `SYAM_OBRIEN`). S1 Table 1
       recommends GIDASPOW for non-isothermal runs; this case isolates
       the drag change at the isothermal baseline, so the cross-effect
       with hot gas can be read off separately from the gas axis.
     * Restitution axis: `mppic_coeff_en1 ∈ {0.80, 0.90}` (baseline
       0.85). Per the step, the PIC baseline maps `c_e` to the PIC
       parcel-parcel damping coefficient, not `des_en_input(1)`.

3. **Case materialization.** `materialize_sweep()` calls
   `build_V_3d_params()` with the case's `U_in_m_s`, `gas_case`, and
   `drag_type`, then overlays `rho_p_kg_m3` and `mppic_coeff_en1` (both
   not exposed by the Day-10 builder because they are PIC-closure
   defaults). The Jinja template is `cases/V_3d/template.mfx.j2`
   (Day-10 R1, every keyword already verified against the MFiX 26.1.2
   namelist reference). The STL is the Day-10 shell (`geometry_0001.stl`,
   76 848 facets) copied into each case dir — identical vessel geometry
   across the sweep. The resulting `.mfx` has, at the critical lines,
   `drag_type = 'GIDASPOW_BLEND'` for case 9, `ro_s0(1) = 10800.0` for
   case 8, and `mppic_coeff_en1 = 0.80` / `0.90` for cases 10 and 11
   (confirmed by direct inspection).

4. **AWS Batch array submission.** The existing
   `src/aws/submit.py --array-root cases/D_sweep13 --array-size 12
   --mfx V_3d_sweep.mfx --job-name d13-sweep` command path is used
   verbatim; `cases/D_sweep13/submit.sh` records the exact invocation
   and leaves the live submission commented out. The dry-run plan
   emitted by `aws.submit` for this configuration is:
   `{"mode": "array", "case": "D_sweep13", "mfx": "V_3d_sweep.mfx",
   "size": 12, "vcpu": 16, "memory_mb": 30000, "nranks": 16}`.

5. **Fan-plot post-processor.** `plot_axis_fans()` reads the sweep
   manifest, loads each case's `V_3D_P_INLET`, `V_3D_P_TOP_BED` and
   `V_3D_CENTERLINE_VG` monitor CSVs via `src.post.read_monitors`, and
   computes time-averaged ΔP = `<p_top − p_in>` [Pa], the Welch PSD peak
   via `src.post.psd.welch_psd`, and the mid-bed centerline v_g mean
   [m/s] — all after a configurable startup window (default 1.0 s). A
   missing monitor file does not raise; it degrades to a NaN point that
   the plotting routine drops.

**Verification against the step's "Done when" criteria.** Full
verification is deferred until the AWS Batch array completes; the
pre-run checks that passed today are: (a) 9/9 Day-13 unit tests pass,
107/107 full suite passes, no regressions in Day-10/11/12 tests; (b) all
twelve `.mfx` files render through `StrictUndefined` Jinja (no missing
template variable); (c) the AWS Batch array dry-run returns the expected
plan without errors; (d) spot-checks on the overridden keyword values
land in the rendered decks (`drag_type`, `ro_s0`, `mppic_coeff_en1`).

**Scope-of-spec caveat.** The density axis (ZrO₂, UO₂) and drag axis
(SYAM_OBRIEN, GIDASPOW_BLEND) each have exactly 2 values as enumerated
in `implementation-steps/day-13.md`, which does not reach the step's
"Done when: each sweep axis has at least 3 runs" threshold. I treated
the enumerated values as authoritative (narrowest reading of the step).
A future extension could add either a mid-density point or a
non-isothermal cross-term (`GIDASPOW_BLEND × ar_1300C`) to lift those
axes to ≥ 3 runs; both choices are out of scope for Day 13 as written.

## What it models (physically)

The sweep answers five questions a coater designer would ask when
moving from the paper validation point to a hypothetical real-fuel
run — each axis maps to a different operating-decision lever:

- **Flow rate (U/U_ms).** The sweep spans S2's full stable-spouting
  range (1.0–1.9) and bookmarks the operating envelope: ΔP and PSD peak
  frequency are both known to be strongly non-linear in `U/U_ms` near
  the spouting threshold (S1 Fig. 2 shows the 10–11 Hz peak sharpening
  at `U/U_ms ≈ 1.3` and broadening by 1.9). Reading the fan plot off
  this axis tells the operator how much flow margin they have before
  the spout collapses (`U/U_ms → 1.0`) or elutriates (`U/U_ms > 1.9`).

- **Gas composition and temperature.** The hot Ar case drops gas
  density ~4× (1.179 → 0.310 kg/m³) and raises viscosity ~4× (1.85e-5
  → 7.48e-5 Pa·s). Both changes depress U_mf and U_ms (per the Day 2
  hand calcs: U_mf drops from 0.33 m/s in Ar at 20 °C to 0.11 m/s in Ar
  at 1400 °C). The Ar/H₂ 50/50 case layers in the ultra-low-ρ hydrogen
  for the actual CVD operating gas. The direction and magnitude of ΔP
  and spout velocity shifts on this axis set the required flow margin
  when scaling from the cold mockup to coating conditions — the single
  biggest open question the sweep is designed to answer.

- **Particle density (ZrO₂ vs UO₂).** UO₂ real kernels are ≈1.8× heavier
  than ZrO₂ at the same 500 µm diameter, so terminal velocity rises as
  √ρ_p (≈ 1.33×) and U_ms rises by the same factor. The density axis
  tells the designer how much extra gas is needed when a real kernel
  replaces the surrogate — a lever that only shows up at real-kernel
  qualification, not during cold mockup development.

- **Drag model.** S1 Table 1 flags that `GIDASPOW_BLEND` outperforms
  `SYAM_OBRIEN` on dense packings near min fluidization. The drag axis
  on this isothermal baseline isolates the drag-law contribution to the
  simulated ΔP and spout velocity; the cross-term with hot gas (where
  S1 recommends GIDASPOW most strongly) can then be inferred by
  combining this axis with the gas axis once both land.

- **Restitution (`mppic_coeff_en1`).** S1 and S2 do not report `c_e` for
  the UTK ZrO₂, so the "0.9 is the default" assumption in
  `params/particles.yaml` is unverified. Sweeping 0.80–0.90 brackets
  the plausible range of smooth-ZrO₂ restitution and tells the operator
  how much of the simulated spout dynamics depends on an assumed
  closure value — important for the final-report "limitations" section
  (PLAN §1.4).

Together, the five axes bound the model's sensitivity to the operating
knobs and material properties that a real coater sees but the Case-V
validation run holds fixed. The fan plots and the summary paragraph
coming out of this sweep are the first direct evidence that the Case-V
closures carry over to Case-D operation, which is the central claim of
PLAN §1.3.
