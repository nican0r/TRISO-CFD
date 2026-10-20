# Digitized validation data

Traces digitized from published figures, used as validation targets for the
Case V (UTK cold-mockup) CFD runs. Every CSV header names its source figure,
conditions and method.

Both source figures are embedded in their PDFs as **vector graphics**. The
values below therefore come from the exact path coordinates, calibrated on
the figure's own tick marks or frame, and not from pixel picking. The
scripts in `notes/` regenerate the CSVs from the PDF page (audit 2026-10-16).

## Files

| File | Source | Observable | Measured or simulated | Script |
|---|---|---|---|---|
| `s1_fig1_centerline_vg_exp.csv` | S1 (Pannala et al. 2006, ORNL/TM-2006/520) Fig. 1, p. 9 | Time-averaged centerline axial gas velocity vs height above the orifice; 7 points, z = 12.8–40.9 mm | **Experiment.** Prandtl static probe in the UTK mockup, 54.5 g of 500 µm ZrO₂, air, 30 m/s inlet | `notes/digitize_s1_fig1.py` |
| `s1_fig1_centerline_vg_sim.csv` | Same figure | Same quantity, 0–173 mm | **Simulation** (ORNL MFiX TFM). Model-to-model cross-check only | `notes/digitize_s1_fig1.py` |
| `s2_fig5_dP_vs_flow.csv` | S2 (Zhou et al. 2005, AIChE paper 284f) Fig. 5, p. 6 | Mean bed ΔP vs flow, 11.8–17.2 SLPM (U_ms = 12 SLPM at the ΔP minimum) | **Experiment.** UTK mockup, 60° cone, **53.9 g**, air | `notes/digitize_s2_fig5.py` |

**Primary target:** `s1_fig1_centerline_vg_exp.csv`. It is the only
measured dataset at our operating point (30 m/s, 54.5 g).

## Limitations

1. **Centerline velocity (S1 Fig. 1, experiment)**
   - S1 (p. 9) warns that the probe biases the readings: it opens an upward
     "bypass" channel for the gas, so no reading was taken at z = 0.
   - All seven points lie inside the bed (the cone top is at about 40 mm).
     There are no measured points in the fountain or freeboard.
   - Compare within the measured span only. Do not extrapolate.
2. **Bed ΔP (S2 Fig. 5)**
   - Flows are in SLPM. S2 does not state the flow controller's reference
     conditions, so converting to actual L/min carries a ~3–12% uncertainty.
   - The measured range stops at about 17 SLPM. Our 22.6 actual L/min case
     sits beyond it, so any comparison is an extrapolation.
   - The inventory was 53.9 g, versus 54.5 g in our case.
3. **No confirmed frequency target**
   - The "17–25 Hz over U/U_ms = 1.3–2.3" band attributed to S2 is not in
     the S2 proceedings text (the abstract gives trends only). Its source is
     unverified.
   - S1 Fig. 2 (about 14.1 → 11.8 Hz over 675–1675 K) comes from the ORNL
     2-inch coater with 8 SLPM N₂. That is a different rig, gas and
     temperature, so it is not a target for the ambient-air case.
   - See `notes/benchmarks.md`.

The former `s1_fig1_centerline_vg.csv` was an invented shape-only
placeholder. It has been deleted. Figures made with it before 2026-10-16
(Day 10/11 centerline overlays) are not validation evidence.
