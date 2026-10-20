"""Digitize S2 (Zhou et al. 2005, AIChE paper 284f) Fig. 5 from vector paths.

Fig. 5 is the U_ms measurement: bed pressure drop vs gas flow (SLPM) for
53.9 g of 0.5 mm ZrO2 in the 60 deg spouted bed, flow stepped DOWN from
full spouting.  Markers are filled navy diamonds; their centres are read
exactly from the PDF and calibrated on the plot-area frame
(x: 9..19 SLPM, y: 980..1160 Pa).

    pdftocairo -svg -f 6 -l 6 284f.pdf p6.svg
    .venv/bin/python notes/digitize_s2_fig5.py p6.svg
"""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT = REPO_ROOT / "data" / "digitized" / "s2_fig5_dP_vs_flow.csv"

HEADER = """\
# S2 Fig. 5 -- EXPERIMENT: bed pressure drop vs gas flow rate, U_ms measurement.
# source: S2 = Zhou, Bruns, Finney, Daw, Pannala & McCollum (2005),
#   "Hydrodynamic Correlations with Experimental Results from Cold Mockup
#   Spouted Beds for Nuclear Fuel Particle Coating", AIChE Annual Meeting,
#   paper 284f, Fig. 5, p. 6.
# conditions: UTK mockup, 60 deg cone, D_c = 50 mm, D_i = 4 mm, 53.9 g of
#   0.5 mm ZrO2 (NOT 54.5 g), humidified air 70-79 F, ~740 mmHg.  Flow was
#   stepped down from full spouting; minimum dP marks U_ms = 12 SLPM.
# units: Q_slpm [standard L/min; MFC reference conditions NOT stated in S2];
#   dP_Pa [Pa] mean bed pressure drop (1 kHz for 1 min per point).
# method: marker centres from the PDF's vector paths, calibrated on the
#   plot-area frame; script notes/digitize_s2_fig5.py.  Exact to < 0.5 Pa.
# note: the highest point is ~17 SLPM; our 30 m/s case (22.6 actual L/min)
#   lies beyond the measured range.
"""


def main(svg_path):
    svg = Path(svg_path).read_text()
    # Plot-area frame (grey) gives the axis extents.
    x0, y1, x1, y0 = map(float, re.search(
        r'stroke="rgb\(50%, 50%, 50%\)"[^>]* d="M ([\d.]+) ([\d.]+) L ([\d.]+) [\d.]+ '
        r'M [\d.]+ [\d.]+ L [\d.]+ ([\d.]+)', svg).groups())
    diamonds = re.findall(
        r'fill="rgb\(0%, 0%, 50%\)"[^>]* d="M ([\d.]+) [\d.]+ L [\d.]+ ([\d.]+) L', svg)
    rows = []
    for cx, cy in diamonds:
        q = 9.0 + (float(cx) - x0) / (x1 - x0) * 10.0
        dp = 980.0 + (float(cy) - y0) / (y1 - y0) * 180.0
        rows.append((q, dp))
    rows.sort()
    OUT.write_text(HEADER + "Q_slpm,dP_Pa\n" + "".join(f"{q:.2f},{p:.1f}\n" for q, p in rows))
    print(f"{len(rows)} points -> {OUT.relative_to(REPO_ROOT)}")
    for q, p in rows:
        print(f"  {q:6.2f} SLPM  {p:7.1f} Pa")


if __name__ == "__main__":
    main(sys.argv[1])
