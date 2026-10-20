# Source audit: operating point and validation targets (2026-10-16)

This audit re-read S1 (ORNL/TM-2006/520) and S2 (AIChE 2005 paper 284f,
6-page NTNU proceedings copy) against what the repo claimed. Data figures
were digitized from the PDFs' vector paths; see `data/digitized/README.md`.

## 1. Where 30 m/s comes from
- **Source: S1 Fig. 1 caption (p. 9):** "bed inventory of 54.5 g of 500 µm
  ZrO2 and an inlet air flow of 3000 cm/s."
- This is the only operating point with a measured centerline velocity
  profile. That is why it was chosen.
- The repo previously attributed it to S2 as "22.6 L/min, upper end of the
  stable range". S2 never states 22.6 L/min.

## 2. Is 30 m/s inside S2's stable range?
- **S2's stable range (pp. 2 and 4):** "1.0 U/U_ms to 1.9 U/U_ms … stable
  spouting conditions. Below 1 U/U_ms, the particles … stop spouting. Above
  2 U/U_ms, the particles are spouted unstably and tend to be carried out."
  S2 Fig. 2 photographs the bed at 1.8, 2.1 and 2.4 U/U_ms.
- **The ratio depends on the flow units:**
  - S2's U_ms = 12 **SLPM** (Fig. 5, 53.9 g). The flow controller's
    reference conditions are not stated.
  - Our 22.6 L/min is an actual flow at about 25 °C and 740 mmHg.
  - At a 0 °C / 760 mmHg reference, U_ms ≈ 13.5 actual L/min and
    U/U_ms ≈ 1.68. At a 20 °C reference, U/U_ms ≈ 1.80. With no
    correction, U/U_ms = 1.88.
- **Conclusion:** 30 m/s lies inside the stable range at 1.7–1.9, about
  5–16% below the onset of carry-over (~2.0).
  - The margin that matters is the *model's*. Its effective U_ms can
    differ from S2's by tens of percent.
  - The Day-13 U/U_ms = 1.1 case shows whether the model's U_ms sits
    near S2's.

## 3. Slugging
- **Classical slugging is not possible here.** Bubbles, and therefore
  slugs, need a superficial velocity above U_mf.
  - S2 Fig. 4 gives U_mf ≈ 0.38 m/s for 0.5 mm ZrO₂ (Geldart B, p. 4).
  - The 32 mm static bed lies entirely inside the cone. The cone reaches
    the 50 mm column diameter at (25 − 2) mm / tan 30° ≈ 40 mm, and is
    about 41 mm across at the bed surface.
  - At Q = 3.77×10⁻⁴ m³/s, the superficial velocity is 0.29 m/s at the
    bed surface and 0.19 m/s in the column. Both are below U_mf.
- The gas therefore passes through the spout and the annulus never
  fluidizes.
- H₀/D_c = 0.64 is also far below the H/D ≳ 1–2 where slugging matters.
- The failure mode at high flow is the one S2 reports: an unstable spout
  with particle carry-over above about 2 U/U_ms.

## 4. Validation targets
| Target | Measured? | Matches our case? |
|---|---|---|
| S1 Fig. 1 centerline v_g, red points | Yes, Prandtl probe | **Yes (primary).** 7 points at z = 13–41 mm |
| S1 Fig. 1, blue line | No, ORNL TFM | Model-to-model only |
| S2 Fig. 5 bed ΔP vs flow | Yes | Partly. Measured to 17.2 SLPM only; extrapolation needed |
| S1 Fig. 2 cycle frequency | Yes, plus TFM | **No.** ORNL 2-inch coater, 8 SLPM N₂, 675–1675 K (~14.1 → 11.8 Hz) |
| "17–25 Hz over U/U_ms = 1.3–2.3" (attributed to S2) | ? | **Unverified.** Not in the S2 proceedings text |

The earlier "S1 ~10–11 Hz near 600 K" was a misreading of S1 Fig. 2.

## 5. Re-plot of existing results against the real measurement
`results/fig_audit_centerline_vs_s1.{png,csv}` (script
`notes/compare_centerline_s1.py`) interpolates the saved profiles at the
measured heights.

| z [mm] | 12.8 | 17.3 | 21.8 | 25.8 | 30.3 | 34.9 | 40.9 |
|---|---|---|---|---|---|---|---|
| S1 experiment [m/s] | 26.6 | 22.3 | 19.1 | 13.1 | 7.3 | 3.8 | 1.9 |
| S1 ORNL TFM | 21.5 | 15.2 | 10.3 | 8.1 | 6.1 | 3.8 | 1.7 |
| Day-10 R3 fixA PIC (t = 1.0–7.0 s) | 3.1 | 2.6 | 2.1 | 1.7 | 1.0 | 0.4 | 0.1 |
| Day-11 CGP-DEM pre-R4 (t = 1.0–2.6 s) | 2.6 | 1.7 | 1.7 | 1.9 | 1.0 | 0.3 | 0.0 |
| Day-10 R5d PIC, dt_max 5e-5 (t = 0.33–0.50 s, r < 1.5 mm) | 15.0 | 10.7 | 6.7 | 4.4 | 2.3 | 1.0 | 0.3 |

**Status: FAIL.** R3 and Day-11 fall 5–10× below the measurement
throughout the spout.

**R5d update (added later on 2026-10-16):** R5d is the R4 mesh plus a
dt_max = 5e-5 s cap. It reaches 0.15–0.56× of the measurement.
- That is 2–5× better than R3 and Day-11, but still **FAIL**.
- The jet now penetrates: spout parcels rise, the annulus moves down, and
  a fountain erupts at t ≈ 0.38–0.50 s.
- The averaging window is only 0.17 s and includes that eruption transient.
- See `results/run_log.csv` row `day10_r5d`.
- **Likely cause:** the jet decays within a few cells of the orifice. This
  is the R1–R3 under-resolution / stub pathology that the R4 change
  (1 mm mesh, straight stub) targeted.
- Neither run includes the R4 fix. The R5d row above is the first
  post-R4 profile.
- ORNL's own TFM also under-predicts in the spout by 20–45% (S1 suggests
  its spout is too wide). This gives a realistic sense of the agreement
  to expect.
