# Digitized validation data

Digitized maps from the figures of C26 (Conry et al. 2026, Nucl. Eng. Des.
456:115009), used as the validation targets. Each CSV is labelled with the
source figure in its header.

## Files

| File | Source figure | Observable | Provenance |
|---|---|---|---|
| `c26_fig4_exp_{10,12,14}slpm.csv` | C26 Fig. 4a, p.6 | Time-averaged particle velocity magnitude [m/s], side view above the bed, experiment PIV | **Experimental** (PIVlab on 430 fps video). Scored against by `src/post/piv_c26.py`. |
| `c26_fig4_model_{10,12,14}slpm.csv` | C26 Fig. 4b, p.6 | Same quantity from PIV of C26's own CFD-CGDEM simulation | **Model** (C26, MFiX 23.2, W = 10). Reference for "C26 model, same pipeline" scores. Resampled onto the matching experiment grid. |

Both sets were digitized on 2026-10-20.

## C26 Fig. 4 (velocity-magnitude maps)

Written by `.venv/bin/python -m src.post.digitize_c26_fig4`, with settings in
`params/piv_c26.yaml` (`fig4` block). The script:

- reads the Fig. 4 JPEG embedded in the C26 PDF
  (`experimental-computational-modeling-approach.pdf`, repo root, gitignored)
  and checks its SHA-256, so the pixel boxes stay valid;
- maps each pixel to a velocity through the figure's own colorbar: nearest
  colour, linear 4.000e-04 to 4.000e-01 m/s (MATLAB jet). Off-colormap pixels:
  0.00 % in all six panels;
- box-filters each map onto 100 columns across the vessel (0.5 mm cells at
  50 mm). The figure's top row is stored first, left wall in column 0, bottom
  row at the masked bed surface. Panels at 10 and 12 slpm give 79 rows; the
  14 slpm panel is narrower in the figure, so it gives 91.

**Limitations.**

1. The panels differ in pixel size and aspect ratio in the figure, so the
   physical height of a map is known only through its aspect ratio
   (2 in. wide, edges at the vessel walls, C26 caption). Each model panel is
   stretched onto the experiment grid at the same flow.
2. Values above 0.4 m/s are clipped by the colorbar.
3. **The digitized maps do not reproduce C26 Table 3.** Scoring model vs
   experiment with `src/post/piv_c26.py`'s metrics on this grid gives CC
   0.390 / 0.872 / 0.838, SSI 0.742 / 0.740 / 0.741 and MSE 0.0057 / 0.0022 /
   0.0033 m²/s² at 10 / 12 / 14 slpm. Table 3 has CC 0.682 / 0.817 / 0.829,
   SSI 0.609 / 0.769 / 0.766 and MSE 0.0068 / 0.0042 / 0.0049. CC at 12 and
   14 slpm agrees within 0.06; the 10 slpm CC does not. SSI depends on the
   grid and the dynamic range, which C26 does not state. C26 presumably
   scored the raw PIV matrices, not the published images. Runs are therefore
   compared both with Table 3 and with C26's model scored through the same
   pipeline (`*_c26model_same_pipeline` columns).
