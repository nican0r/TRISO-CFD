# Benchmarks reference — Day 8 onwards

What each Case V run produces, which published papers it can defensibly be
benchmarked against, and which comparisons are NOT valid.  Scope: Day 8
(V_2d template retarget) through Day 13 (parametric design study).  Days
1-7 (hand-calcs, flat-bottom sweep) are out of scope here.

The core distinction throughout: **experimental anchors are
model-neutral**; **model-vs-model comparisons are not validation**.  A
pressure transducer on the UTK rig doesn't know whether you ran TFM, DEM,
or PIC — if the measurement reports 17-25 Hz, any valid simulation must
reproduce 17-25 Hz.  By contrast, a TFM-predicted centerline v_g from
S1 overlaid on your PIC result is a model cross-check, not validation.

> **Source audit 2026-10-16.** S1 and S2 were re-read from the PDFs, and
> both data figures were digitized from their vector paths
> (`data/digitized/README.md`). Findings:
> - **S1 Fig. 1** contains both an experiment (red, Prandtl probe, UTK
>   mockup, 54.5 g, 3000 cm/s inlet) and the ORNL TFM (blue). It is the
>   **only measured dataset at our operating point**, and it is the
>   source of the 30 m/s inlet velocity.
> - **S1 Fig. 2** is the ORNL 2-inch coater with 8 SLPM N₂ at 675–1675 K,
>   measuring about 14.1 → 11.8 Hz. That is a different rig, gas and
>   temperature, so it is not an ambient-air target. The "~10–11 Hz near
>   600 K" figure quoted earlier was a misreading.
> - **S2** (the 6-page proceedings copy) gives U_ms = 12 SLPM (Fig. 5,
>   53.9 g), the ΔP-vs-flow curve over 11.8–17.2 SLPM, and the stable
>   range 1.0 ≤ U/U_ms ≤ 1.9 (unstable carry-over above 2). It does **not**
>   contain "17–25 Hz over U/U_ms = 1.3–2.3". That band's source is
>   unverified; possibly the full paper or Zhou–Finney 2012.
> - There is currently **no confirmed measured frequency target** for
>   Case V.

---

## 1. Benchmark-paper catalog

Short IDs used throughout the per-day tables.  "E" = primarily
experimental; "S" = simulation; "E+S" = both in the same paper.

| ID | Full reference | Type | Role in this project |
|---|---|---|---|
| **S1** | Pannala, Daw, Boyalakuntla & Finney, "Process Modeling Phase I Summary Report for the AGR Fuel Development and Qualification Program," ORNL/TM-2006/520, 2006. | E+S | Fig. 1: centerline v_g in the UTK mockup at 30 m/s and 54.5 g. **Experiment (Prandtl probe) plus ORNL TFM**; this is the primary Case V target. Fig. 2: inlet-pressure cycle frequency in the **ORNL 2-inch coater** (8 SLPM N₂, 675–1675 K, about 14.1 → 11.8 Hz). Exp + sim, but not comparable to ambient air. Table 1: TFM closures (`phi=15°`, `ep_star=0.42`, LUN_1984 PDE). |
| **S2** | Zhou, Bruns, Finney, Daw et al., "Hydrodynamic correlations from cold mockup spouted beds for nuclear fuel particle coating" (UTK/ORNL cold mockup, AIChE 2005; follow-up Zhou-Finney 2012). | E | Experimental UTK rig (500 µm ZrO₂, humidified air 70–79 °F, D_c=50 mm / D_i=4 mm / 60° cone). Measured: U_ms = 12 SLPM (Fig. 5, 53.9 g); ΔP vs flow 11.8–17.2 SLPM (Fig. 5); U_mf vs d_p (Fig. 4); stable spouting 1.0–1.9 U/U_ms, carry-over above 2. The **17–25 Hz** band attributed here earlier is **not in the proceedings text** (audit 2026-10-16) and is unverified. |
| **Pannala07** | Pannala, Daw, Finney, Boyalakuntla, Syamlal, O'Brien, "Simulating the dynamics of spouted-bed nuclear fuel coaters," *Chem. Vapor Deposition* 13(9):481, 2007.  DOI 10.1002/cvde.200606562. | S | ORNL TFM in MFiX, **2D axisymmetric cylindrical**.  Reports 12 Hz dominant pulsation for 500 µm ZrO₂.  Simulation-only paper; cross-check, not validation. |
| **Conry26** | Conry, Chuahy, Oyedeji, Finney, Heldt, López-Honorato, "Development of a coupled experimental-computational approach for engineering optimization of spout-fluidized bed particle coating systems," *Nucl. Eng. Des.* 456:115009, 2026.  DOI 10.1016/j.nucengdes.2026.115009. | E+S | Modern ORNL CFD-DEM paper with PIV validation of spout and annulus velocity fields.  PIV data is the experimental anchor; CFD-DEM part is methodological precedent for Days 11-12. |
| **Marshall17** | Marshall, "Spouted bed design considerations for coated nuclear fuel particles," *Powder Technology* 316:421-425, 2017.  DOI 10.1016/j.powtec.2017.01.008.  INL/CON-15-36799, free on OSTI purl/1367510. | S | **Design paper, not a simulation paper.**  CPFD Barracuda VR (MP-PIC) is invoked once, qualitatively, to confirm pulsatory spouting.  No PSD frequency, ΔP curve, U_ms, mesh, or closure parameters are reported.  Geometry (D_c=152 mm, curvilinear 22°-116°, multi-port nozzle) differs fundamentally from Case V.  **Methodological precedent only.** |
| **MB10** | Marshall & Barnes, "Mining Process and Product Information From Pressure Fluctuations Within a Fuel Particle Coater," *J. Eng. Gas Turbines Power*, 2010.  DOI 10.1115/1.3126772. | E+S | Analyses pressure spectra from the INL 6-inch coater.  **Paywalled at ASME; not yet accessed.**  If accessible, this is the closest quantitative Marshall-adjacent frequency anchor. |
| **Banerjee18** | Banerjee, Guenther, Rogers, "Validating the MFiX-DEM Model for Flow Regime Prediction in a 3D Spouted Bed," NETL-PUB-21381, OSTI biblio/1427022, 2018. | S+E | MFiX-DEM 3D spouted bed with spectral analysis of pressure drop fluctuations.  Validates flow-regime map against experiment.  Primary methodological precedent for Days 11-12 CFD-DEM. |
| **NETL-PIC-TUT** | NETL MFiX tutorial `tutorials/pic/spouted_bed_3d` (shipped with MFiX 26.1.2). | S | Canonical MFiX-PIC 3D spouted-bed template (D_c=100 mm, D_i=15 mm, full-height stub, 22 028-facet implicit-sampled STL, SYAM_OBRIEN drag, SCHAEFFER friction).  **Reference template for closure values, not a validation benchmark.** |
| **Mathur-Gishler** | Mathur & Gishler, "A technique for contacting gases with coarse solid particles," AIChE J. 1(2):157, 1955. | — | Classical U_ms correlation for cylindrical spouted beds.  Used for pre-run sanity check that operating point is above minimum spouting. |
| **Olazar** | Olazar, San José, Aguayo, Arandes, Bilbao, "Stable operation conditions for gas-solid contact regimes in conical spouted beds," *Ind. Eng. Chem. Res.* 31:1784, 1992.  Related: San José et al. stability maps for conical geometries. | — | Stability-map correlation for conical spouted beds.  Gives D_c/D_i and cone-angle bounds; used for operating-point sanity check (your D_c/D_i=12.5 and 60° cone sit at the published upper stability limit). |

---

## 2. Validation hierarchy

Within each day's table, benchmarks are ranked by validation strength:

1. **Direct experimental anchor** — simulated observable vs physically
   measured observable, same geometry, same operating point, same
   particle/gas system.  Highest validation strength.
2. **Scaled experimental anchor** — simulated observable vs
   experimental data at a scaled operating point, with explicit
   dimensionless-group matching (Ar, U*, Re_p).  Medium strength.
3. **Model-to-model cross-check** — simulated observable vs a different
   published simulation of the same system.  Low strength; shows
   methodological consistency, not validation.
4. **Methodological precedent** — citation that establishes the method
   choice is defensible.  Zero validation strength; literature cover.

---

## 3. Per-day benchmark table

### Day 8 — V_2d template retarget (`results/fig_d8_V_2d_geometry.png`)

**What ran:** No simulation.  Mesh preprocessing + MFiX startup only to
verify the UTK/ORNL geometry (D_c=50 mm, D_i=4 mm, 60° cone,
H_static=32.2 mm from 54.5 g inventory) renders a clean .mfx and that
MFiX 26.1.2 accepts the closure stack (`SYAM_OBRIEN`, `SCHAEFFER` +
`GIDASPOW_PCF` blending, `LUN_1984` PDE).  Pseudo-2D planar quadric
slab.

**Observables produced:** fluid-cell count (9134/10 000, 110 cut cells),
geometry preview figure, template provenance.

**Benchmarkable against:** nothing quantitatively.  This is a solver-sanity
step, not a physics result.

**Methodological precedent (not benchmark):** none required — Day 8 is
infrastructure.

**NOT valid comparisons:** anything with PSD, v_g, or ΔP, because no
transient was run.

**Open audit items:** none.  Day 8 is done.

---

### Day 9 — V_2d_day9 TFM 2D smoke test (`results/fig_d9_V_2d_*`)

**What ran:** 2D planar quadric slab (same geometry as Day 8) with
`bc_v_g=30 m/s` MI at the orifice, TFM, tstop=3 s, 20.7 min wall.
Reported: PSD peak 1.60 Hz, ΔP range -81 to +479 Pa, retention 94.1 %,
spout/annulus/fountain visible at t=2.5 s (mean ε_s: spout 0.11,
annulus 0.22, fountain cells 1067).

**Observables produced:** solids-fraction frames at 10 timestamps,
inlet pressure trace at 1 kHz, inventory trace, Welch PSD on inlet
pressure.

**Benchmarkable against:**

| Observable | Benchmark | Strength | Notes |
|---|---|---|---|
| Spout/annulus/fountain **existence** at t=2.5 s | S2 (qualitative) | Methodological | Confirms the retargeted template reproduces three-zone structure.  No quantitative velocity match claimed. |
| ΔP sign and order of magnitude (hundreds of Pa) | S2 (qualitative) | Methodological | Bed hydrostatic head is `ρ_p·ε_s·g·H_static ≈ 6050·0.57·9.81·0.032 ≈ 1.08 kPa`; observed ΔP range is a plausible fraction. |

**NOT valid comparisons:**

| Observable | Reason it is NOT valid |
|---|---|
| **PSD peak 1.60 Hz vs S2 17-25 Hz or S1 10-11 Hz** | Planar 2D slab geometry has 2D-wavelength modes.  The 17-25 Hz and 10-11 Hz are 3D azimuthal spout-neck oscillations and axisymmetric breathing modes respectively.  Day-9 PSD is a qualitative artefact of the slab, not a prediction of the 3D rig.  Explicitly noted in `notes/day9_summary.md`. |
| Centerline v_g vs S1 Fig. 1 | 2D slab is not axisymmetric; "centerline" has no analogue to the 3D spout. |
| vs Pannala07 12 Hz | Pannala is 2D axisymmetric cylindrical, not 2D Cartesian slab — fundamentally different symmetry. |

**Open audit items:** none.  Day-9 was explicitly a smoke test and the
summary already flags the PSD as qualitative.

---

### Day 10 — V_3d_day10 TFM 3D STL cut-cell (`results/fig_d10_V_3d_*`)

**What ran:** 3D STL cut-cell TFM, graded mesh 14×56×14 (10 976 cells,
4556 fluid = 41.5 %), tstop=5.501 s, 38.3 min wall.  Known STL F_AT
mis-classification: expected ~8600 fluid cells (vessel/box ratio 78.6 %),
got 4556.  Jet under-spouts: max |V_gas|=23.8 m/s (should be ≥ 30 at
orifice), retention=100 %, ΔP range -38 to 0 Pa (vs expected ~1 kPa),
PSD peak 0.98 Hz (noise floor).

**Observables produced:** centerline v_g vs height (binned), inlet
pressure PSD, ΔP and inventory time series, CFL per VTK frame.

**Benchmarkable against:** **nothing quantitatively.**  Pipeline is
end-to-end but outputs are not physically valid because of the F_AT
near-axis mis-classification (see `notes/day10_summary.md`).

**What the pipeline CAN be used for retrospectively:**

| Use | Benchmark | Strength |
|---|---|---|
| Framework test — did the solver reach tstop without `DT<DT_MIN`? | — | Infrastructure |
| Mesh/cut-cell diagnostic — how far below the expected fluid-cell count did the open-STL preprocessor land? | NETL-PIC-TUT (22 028-facet reference) | Methodological |

**NOT valid comparisons (Day-10 results as published):**

| Observable | Reason it is NOT valid |
|---|---|
| Centerline v_g vs S1 Fig. 1 | Near-axis cells BLOCKED; jet decays within 2-3 cells rather than carrying particles into the fountain.  The overlay is in the deliverables but **not a validation claim**. |
| PSD 0.98 Hz vs S2 17-25 Hz or S1 10-11 Hz | No spout → no pulsation → noise floor. |
| Retention 100 % vs S2 bed-expansion data | No particles ejected into fountain; comparing retention is meaningless. |
| vs Pannala07 12 Hz | Same reason. |
| vs Marshall17 pulsatory regime | Different regime (under-spouting vs pulsatory). |

**Open audit items:**

1. The committed Day-10 figures (`fig_d10_V_3d_centerline_vg.png`,
   `fig_d10_V_3d_psd.png`) include S1/S2 overlays.  Captions must
   state: "comparison invalid due to STL F_AT mis-classification; see
   day10_summary.md §Known issue."  Alternatively, remove the overlays
   from these specific figures and keep only the simulated curve.
2. **~~Placeholder S1 Fig. 1 trace.~~  RESOLVED 2026-10-16.**  Replaced by
   vector-exact digitizations `s1_fig1_centerline_vg_{exp,sim}.csv`.
   Day-10/11 centerline figures made before that date used the invented
   placeholder and are not validation evidence.

---

### Day 10 PIC pivot — V_3d PIC (planned, not yet run)

**Planned run:** 3D STL cut-cell with the implicit-SDF STL
(`src/make_stl.build_spouted_bed_stl_implicit`, dense facet set via
marching cubes), `solids_model='PIC'`, Harris-Crighton stress closure,
NETL `spouted_bed_pic_3d` tutorial coefficients (pinned in
`params/geometry.yaml:spouted_bed_V_3d_pic`: `fric_exp_pic=3.0`,
`fric_non_sing_fac=1.0e-7`, `psfac_fric_pic=100.0`,
`mppic_coeff_en1=0.85`, `mppic_coeff_en_wall=0.85`,
`mppic_coeff_et_wall=1.0`, `mppic_velfac_coeff=1.0`,
`des_interp_scheme='LINEAR_HAT'`, `des_epg_clip=0.42`,
`ic_pic_const_statwt=4.2`, `bc_pic_mi_const_statwt=5.0`). Stub tube
is now `L_stub_m = 2.0e-2` (20 mm = 10 × R_i), per Day-10 R1 NETL-clone
redesign in `params/geometry.yaml:spouted_bed_V_3d` (uniform 2 mm
Cartesian mesh, full-face MI at box bottom carved by the stub-cylinder
STL — not the earlier 10 mm short stub).

**Planned observables:** centerline v_g, inlet-pressure PSD, ΔP,
inventory, spout/fountain structure from VTP particle output.

**Benchmarkable against (if run succeeds):**

| Observable | Benchmark | Strength | Notes |
|---|---|---|---|
| Centerline v_g(y), z = 13–41 mm | **S1 Fig. 1 experiment** (`s1_fig1_centerline_vg_exp.csv`) | **Direct experimental anchor (primary)** | Prandtl probe, UTK mockup, 30 m/s, 54.5 g: same operating point. The probe biases readings upward (S1 p. 9). |
| Centerline v_g(y) | S1 Fig. 1 ORNL TFM (`..._sim.csv`) | Model-to-model cross-check | Same figure, blue line. |
| Inlet-pressure PSD peak frequency | "17–25 Hz" attributed to S2 | **Unverified** | Not in the S2 proceedings text. Do not claim agreement until the source is found. |
| Inlet-pressure PSD peak frequency | S1 Fig. 2 | **Not valid** | Different rig (ORNL 2-inch), gas (N₂), flow (8 SLPM) and temperature (≥ 675 K). |
| Spout and annulus velocity fields | Conry26 PIV | Direct experimental anchor | Modern ORNL PIV; comparable at bulk-field level. |
| Bed ΔP | S2 Fig. 5 (`s2_fig5_dP_vs_flow.csv`) | Experimental, **secondary** | Measured only up to 17.2 SLPM, below our 22.6 actual L/min, so comparing means extrapolating. 53.9 g inventory. SLPM reference conditions are not stated. |
| Pulsatory regime confirmation | Marshall17 (qualitative) | Methodological precedent | Marshall confirms pulsatory is the operative TRISO-coater regime.  Note the thesis-framing tension: Case V operates at U/U_ms=1.9 (above U_ms, coherent spouting), while Marshall17 operates below U_ms (pulsatory).  Resolve before using Marshall17 as a regime anchor. |
| PSD peak frequency | **MB10 pressure spectra from INL 6-inch coater** | Scaled experimental | Requires paywalled MB10 access + Glicksman scaling between MB10's hot Ar/H₂ at 1400 °C and Case V's cold air at 25 °C. |
| 12 Hz axisymmetric mode | Pannala07 TFM | Model-to-model cross-check | Two different models (TFM axi, PIC 3D) of the same physical system should agree on bulk pulsation to within ~2× factor.  Not a validation. |

**NOT valid comparisons:**

| Observable | Benchmark | Reason |
|---|---|---|
| Granular temperature θ_m | S1 Table 1 | PIC uses Harris-Crighton isotropic stress, not kinetic theory PDE; θ_m is not a PIC output. |
| Frictional-stress / SCHAEFFER-regime diagnostics | S1 Table 1 | PIC applies SCHAEFFER label through a different code path (Harris-Crighton solid pressure); not comparable at closure level. |
| Marshall17 quantitative PSD/ΔP/U_ms | — | Marshall17 reports **zero** quantitative CFD numbers; nothing to compare against. |
| Marshall17 geometry (D_c=152 mm, curvilinear, multi-port) | Any Case V output | Fundamentally different geometry; no scaling available in the paper. |

**Open audit items:**

1. **~~Classify every S1 figure as "exp" or "sim."~~  RESOLVED 2026-10-16.**
   Figs. 1 and 2 each carry both. Fig. 1's experiment is the UTK mockup;
   Fig. 2's is the ORNL 2-inch coater. See the source-audit box at the
   top of this file.
2. **~~Confirm stub topology.~~  RESOLVED (Day-10 R1).**  The Day-10
   R1 NETL-clone redesign extended `L_stub_m` to `2.0e-2` (= 20 mm =
   10 × R_i) and switched to a uniform 2 mm Cartesian mesh with the MI
   applied across the FULL box bottom face; the STL stub cylinder
   carves the inflow to the orifice footprint. `cad_propagate_order`
   and `set_corner_cells` are intentionally NOT set — NETL's shipped
   tutorial does not set them and they interact pathologically with
   graded meshes + dense STL (the F_AT trap that killed the Day-10
   initial attempt).
3. **Resolve coherent-vs-pulsatory framing.**  Case V's `U_in=30 m/s =
   1.9×U_ms` claim targets coherent spouting; Marshall17 explicitly
   describes INL operation as pulsatory (below U_ms).  Decide which
   regime Case V actually models and align the thesis.
4. **~~Verify U_ms correlation source.~~  RESOLVED.** S2's direct
   measurement (U_ms = 12 L/min = 0.1019 m/s) is now the primary
   anchor; Olazar 1992 is the supporting correlation class. See
   `params/geometry.yaml:operating_point_V` and cross-cutting audit
   item 3 in §4 below.
5. **Chase MB10 institutional access.**  If accessible, MB10 is the
   only Marshall-adjacent paper with quantitative pressure spectra.

---

### Day 11-12 — CFD-DEM residence-time histograms (planned)

**Planned run:** Full 3D CFD-DEM with the same corrected STL geometry
as the Day-10 PIC pivot (`cases/V_3d/template_dem.mfx.j2`, built by
`src/make_case.py:build_V_3d_dem_params`).  N_real = 1.376×10⁵
particles (54.5 g / 500 µm ZrO₂, 6050 kg/m³); soft-sphere
`kn=kn_w=1000 N/m`, `kt_fac=kt_w_fac=2/7`, `mew=mew_w=0.3`,
`des_en_input=des_en_wall_input=0.9`, `des_etat_fac=des_etat_w_fac=0.5`
(all pinned in `params/geometry.yaml:spouted_bed_V_3d_dem`). Default
is **CGP-DEM** with `cgp_stat_wt=10.0` (`solids_model='CGP'`) → parcel
count ~1.4×10⁴ (same order as Day-10 PIC's 32 k), target `dem_dt_s =
2.0e-5` s (~Rayleigh dt at CGP×10). `cgp_factor=1.0` selects pure DEM
(`solids_model='DEM'`). Estimated run cost — **cloud, not laptop.**

**Planned observables:** particle residence-time histograms in
spout/fountain/annulus, individual particle trajectories, circulation
time distribution, gas-phase fields.

**Benchmarkable against:**

| Observable | Benchmark | Strength | Notes |
|---|---|---|---|
| Spout and fountain velocity fields | Conry26 PIV | Direct experimental anchor | Same ORNL vessel class, modern PIV; this is the strongest Day 11-12 anchor. |
| Pressure PSD peak frequency | "17–25 Hz" attributed to S2 | **Unverified** | See the source-audit box at the top; no confirmed frequency target. |
| Pulsatory-regime pressure dynamics | Banerjee18 MFiX-DEM validation | Model-to-model cross-check | Same MFiX-DEM framework; validates the methodology. |
| Methodology | Marshall17 (MP-PIC-on-TRISO), Conry26 (CFD-DEM-on-ORNL) | Methodological precedent | Modern ORNL and INL both use particle-based methods; literature cover. |
| Particle residence time distribution | Conry26 particle tracks (if reported) | Direct cross-check | Conry's CFD-DEM output is the closest-method comparator. |

**NOT valid comparisons:**

| Observable | Reason |
|---|---|
| Individual-particle contact-force statistics | No ORNL/INL paper reports these; experiments cannot measure them. |
| Precise annulus packing (`ε_s_bed=0.57` vs `1-ep_star=0.58`) | DEM is Lagrangian; packing is an emergent property, not a closure.  Comparing emergent packing to TFM's closure-prescribed packing is category confusion. |

**Open audit items:**

1. Decide between full DEM and CGP-DEM before provisioning cloud time.
   CGP-DEM is cheaper but may blur residence-time histograms in the
   spout (small particle count per parcel).
2. The CVD-deposition coupling for Day 13+ relies on these residence
   times — residence-time distribution tails are the deposition
   non-uniformity signal.  Instrument tail-sampling explicitly.

---

### Day 13 — Parametric design study (planned)

**Planned sweeps:** per PLAN.md §1.3, Case D variants —
(i) argon ambient, (ii) argon at ~1300-1600 °C, (iii) Ar/H₂ 50/50 mol
at coating T; plus UO₂ real-kernel sensitivity (ρ_p=10 800 kg/m³);
plus U/U_ms ∈ [1.1, 1.9] sweep; drag-model sensitivity (SYAM_OBRIEN vs
BVK vs GIDASPOW); restitution coefficient sweep.

**Planned observables:** parametric sensitivity of spout stability,
circulation time, pulsation frequency, bed expansion.

**Benchmarkable against:**

| Observable | Benchmark | Strength | Notes |
|---|---|---|---|
| Minimum spouting velocity vs geometry | Mathur-Gishler (cylindrical) and Olazar (conical) correlations | Correlation-based cross-check | Case D's D_c/D_i=12.5 is at the published upper stability limit; the sensitivity sweep should confirm this. |
| Pulsation frequency vs operating T | Marshall17 qualitative T-dependence (spouting onset ~400 °C in INL coater) | Methodological precedent | Marshall notes spouting does not initiate below ~400 °C; your hot-gas sweep should show the same qualitative trend if it drops into that regime. |
| Drag-model sensitivity for conical spouted beds with heavy particles | Setarehshenas et al., *J. Taiwan Inst. Chem. Eng.* 2016, DOI 10.1016/j.jtice.2016.04.005 | Model-to-model cross-check | Compared Gidaspow, SYAM_OBRIEN, Gibilaro, Ma-Ahmadi in MFiX TFM for ZrO₂-class particles. |
| Pulsation at coating T | Pannala07 TFM cold-to-hot comparison | Model-to-model cross-check | Pannala reports pulsation shift between cold mockup and hot process. |
| UO₂ real-kernel sensitivity (ρ=10 800 kg/m³) | — | None available | No published cold-mockup data with real UO₂; this is a new regime.  Report as parametric extrapolation only. |

**NOT valid comparisons:**

| Observable | Reason |
|---|---|
| vs Marshall17 at 1400 °C with Ar/H₂ | Marshall's geometry (152 mm, curvilinear) and nozzle (multi-port) are fundamentally different.  Dimensionless scaling (Ar, U*) would be required, and even then only matches one of Marshall's four coating-layer stages at a time. |

**Open audit items:**

1. Define exactly what "sensitivity" means for each sweep — threshold
   for calling an operating point "spouting" vs "non-spouting," and
   whether the metric is PSD peak existence, spout-visible fraction of
   simulation time, or something else.
2. Decide whether UO₂ real-kernel is a stretch goal (PLAN.md §1.3
   lists it as "sensitivity") or a required deliverable.

---

## 4. Cross-cutting open audit items

These apply to every Case V run from Day 10 onwards and need to be
resolved before the final REPORT.md:

1. **~~Audit S1's figure provenance.~~  RESOLVED 2026-10-16.**  See the
   source-audit box at the top and `data/digitized/README.md`.
2. **~~Re-digitize placeholder validation traces.~~  RESOLVED 2026-10-16.**
   S1 Fig. 1 (exp + sim) and S2 Fig. 5 are digitized from vector paths
   (`notes/digitize_s1_fig1.py`, `notes/digitize_s2_fig5.py`).
3. **~~Document the U_ms correlation.~~  RESOLVED (2026-10).**  See
   `params/geometry.yaml` `operating_point_V` block (lines 371-478):
   `U_ms = 0.1019 m/s` is S2's **direct experimental measurement**
   (12 L/min for 500 µm ZrO₂ in the UTK rig), not a correlation output.
   Olazar (1992) conical correlation gives 0.077 m/s (24% below S2,
   within Olazar's ±30% band) and is the correct correlation CLASS;
   Mathur-Gishler (cylindrical) gives 0.245 m/s and is explicitly
   flagged as the wrong formula for this geometry. The derived
   `U_over_U_ms = 1.88` lives in the same yaml block.
4. **Resolve coherent-vs-pulsatory regime framing.**  Marshall17
   describes INL operation as pulsatory (below U_ms); Case V's current
   operating-point description is "coherent spouting at 1.88×U_ms"
   (`params/geometry.yaml:operating_point_V.U_over_U_ms`). S2 reports
   stable coherent spouting across U/U_ms ∈ [1.0, 1.9] (carry-over above
   2), so 1.88 is at the upper edge of S2's stable range. S2's U_ms is in
   SLPM with unstated reference conditions; in actual L/min the ratio is
   about 1.7–1.9. Either way this is distinct from Marshall17's
   below-U_ms pulsatory regime. The thesis framing should cite S2's
   stable-spouting band, not Marshall17's pulsatory regime.
5. **PIC closure substitution note.**  When citing S1 Table 1 TFM
   closures (`phi=15°`, `ep_star=0.42`, `c_e=0.9`) in the final report,
   state explicitly which values are consumed by the PIC path
   (`ep_star` via `des_epg_clip` only) and which are dead parameters
   from the TFM path (`phi`, `c_e`).  See `src/make_case.py:build_V_3d_params`
   docstring for the current substitution.
6. **Find the source of the "17–25 Hz over U/U_ms = 1.3–2.3" band.**
   It is not in the S2 proceedings text. Candidates: the full S2
   paper, Zhou–Finney 2012, Pannala et al. 2004. Until it is found,
   Case V has no confirmed measured frequency target.
7. **MB10 institutional access.**  Marshall & Barnes 2010 is the only
   Marshall-adjacent paper with quantitative pressure spectra.  Attempt
   access via institutional ASME subscription.

---

## 5. Validation strength summary — final REPORT.md framing

The defensible Case V validation story after Day 13:

> *"The MFiX-{PIC|DEM} spouted-bed model is validated against the
> UTK/ORNL cold-mockup experimental dataset (S2, Zhou et al. 2005;
> S1 Fig. 1 experiment, ORNL/TM-2006/520) via (a) centerline axial gas
> velocity in the spout (S1 Fig. 1, Prandtl probe), (b) spout and
> annulus velocity fields vs Conry et al. 2026 PIV, and (c) bed
> pressure drop (S2 Fig. 5, extrapolated).  Inlet-pressure PSD
> frequency is reported but has no confirmed measured target.  Physical
> parameters (particle, geometry, operating point) are sourced from
> the same experimental papers.  MP-PIC closure values follow NETL's
> `tutorials/pic/spouted_bed_3d` reference template, consistent with
> the MP-PIC methodology established by Marshall 2017 for INL's
> production TRISO coater.  Pannala et al. 2007 provides a
> 2D-axisymmetric TFM cross-check; Banerjee et al. 2018 provides the
> MFiX-DEM precedent for Day 11-12.  Model-specific intermediate
> quantities (granular temperature, SCHAEFFER-regime stress) in S1
> Table 1 are TFM-specific and not substituted into the PIC/DEM
> closure stack."*
