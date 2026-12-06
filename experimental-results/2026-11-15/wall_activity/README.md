# Wall activity, session 2026-11-15 (computed 2026-11-20)

- W (Pi camera, wall patch ROI x 330-970, y 730-1040): fraction of ROI pixels whose intensity changed by more than 12 DN
  between frames 100 ms apart (per-pair noise sigma ~1 DN; "active" = >2 % of pixels changed). scripts/w_activity.py.
- S (iPhone 240 fps): front glass-contact layer in the cone, 1-9 mm below the bed surface, patch cols xc-112..xc-16;
  phase correlation between frames 25 ms apart, down-wall speed = vertical image speed / cos(29.8 deg) / px_per_mm
  (axis-plane scale; the front wall is nearer the camera, so speeds are high by a few %, not corrected).
  Spikes > 8 mm/s from a 3-point median replaced. C25 parameters (Conry et al. 2025, CES 306, 121197) with their
  +-2 mm/s dead band, which is also ~2-4x our 25 ms noise sigma (0.5-0.9 mm/s). scripts/s_wall.py, c25params.py.
- Windows: whole clip after the slate/exposure skip (27-64 s), not the 26 s PIV window.

## Nov 5 (bottled N2) comparison, added 2026-11-21
Same pixel-change test on the 2026-11-05 W runs (~/piv_runs, 40 fps, 12 s each, ROI "380 630 660 740", every 4th frame
= 100 ms): WACT_DIR=~/mnt/piv_runs WACT_ROI="380 630 660 740" python3 scripts/w_activity.py <run dir> N5_<run> 4.
Results: nov05_N2_wall_activity.csv. Different camera position and lighting from Nov 15 (fully rearranged level ~45-55 %
of ROI pixels vs ~25-33 %), so compare the active fraction, not the raw percentages.
