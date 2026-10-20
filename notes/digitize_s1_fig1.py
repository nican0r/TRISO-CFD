"""Digitize S1 (ORNL/TM-2006/520) Fig. 1 from the PDF's vector paths.

Fig. 1 is embedded as vector graphics, so the experimental markers and the
simulation polyline can be read exactly (no pixel picking). Steps:

    pdftocairo -svg -f 23 -l 23 Pub2422.pdf p23.svg
    .venv/bin/python notes/digitize_s1_fig1.py p23.svg

Axis calibration uses the tick marks on the frame (frame space =
matrix(1,0,0,-1,0,792)): x ticks 0..18 cm, y ticks 0..3500 cm/s.  The data
paths carry their own transform matrix(a,0,0,d,0,792); both are mapped to
page coordinates before calibration.  Writes the experimental and
simulated traces to data/digitized/s1_fig1_centerline_vg_{exp,sim}.csv.
"""
import re
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = REPO_ROOT / "data" / "digitized"

RED = 'stroke="rgb(100%, 0%, 0%)"'
BLUE = 'stroke="rgb(0%, 0%, 100%)"'


def _page_xy(d_attr, transform):
    """Return the M/L vertices of a path in page coordinates (y up)."""
    a, _, _, d, e, f = map(float, re.findall(r"[-\d.]+", transform))
    pts = []
    # Only the leading polyline (M then L...): stop at the first curve.
    for cmd, x, y in re.findall(r"([ML]) ([-\d.]+) ([-\d.]+)", d_attr.split(" C ")[0]):
        if cmd == "M" and pts:
            break
        px, py = a * float(x) + e, d * float(y) + f
        pts.append((px, 792.0 - py))  # flip to frame space (y up)
    return np.array(pts)


def _calib(svg):
    xt = sorted({float(m) for m in re.findall(r'd="M ([\d.]+) 352\.378906 L \1 355\.199219', svg)})
    yt = sorted({float(m) for m in re.findall(r'd="M 172\.859375 ([\d.]+) L 175\.199219 \1', svg)})
    assert len(xt) == 10 and len(yt) == 8, (xt, yt)
    kx = np.polyfit(xt, np.arange(0, 19, 2), 1)          # page x -> cm
    ky = np.polyfit(yt, np.arange(0, 3501, 500), 1)       # page y -> cm/s
    resid = np.polyval(ky, yt) - np.arange(0, 3501, 500)
    return kx, ky, float(np.abs(resid).max())


def main(svg_path):
    svg = Path(svg_path).read_text()
    kx, ky, yres = _calib(svg)
    paths = re.findall(r'<path [^>]*?(stroke="rgb\([^"]*\)")[^>]* d="([^"]*)" transform="([^"]*)"', svg)
    # The first red/blue path of each colour is the plot; the second is the legend swatch.
    red = next(p for p in paths if p[0] == RED)
    blue = next(p for p in paths if p[0] == BLUE)
    exp = _page_xy(red[1], red[2])
    sim = _page_xy(blue[1], blue[2])
    print(f"y-axis calibration max residual: {yres:.1f} cm/s")
    for name, pts in (("exp", exp), ("sim", sim)):
        z_m = np.polyval(kx, pts[:, 0]) / 100.0
        v = np.polyval(ky, pts[:, 1]) / 100.0
        fname = OUT_DIR / f"s1_fig1_centerline_vg_{name}.csv"
        body = HEADERS[name].format(yres=yres) + "y_m,v_g_m_s\n" + "".join(
            f"{zz:.4f},{vv:.2f}\n" for zz, vv in zip(z_m, v))
        fname.write_text(body)
        print(f"{name}: {len(pts)} points -> {fname.relative_to(REPO_ROOT)}")


_COMMON = """\
# source: S1 = Pannala, Daw, Boyalakuntla & Finney (2006), ORNL/TM-2006/520,
#   "Process Modeling Phase I Summary Report for the AGR Fuel Development and
#   Qualification Program", Fig. 1, p. 9 (PDF p. 23).
# conditions (Fig. 1 caption): UTK cold-mockup spouted bed, 54.5 g of 500 um
#   ZrO2, inlet air 3000 cm/s (= 30 m/s at the 4 mm orifice), ambient.
# method: extracted from the PDF's vector paths (exact vertex coordinates),
#   calibrated on the frame tick marks; script notes/digitize_s1_fig1.py.
#   y-axis calibration residual <= {yres:.0f} cm/s; x residual negligible.
# units: y_m [m] height above the orifice; v_g_m_s [m/s] time-averaged
#   centerline axial gas velocity.
"""
HEADERS = {
    "exp": "# S1 Fig. 1 -- EXPERIMENT (red markers).\n" + _COMMON + """\
# measurement: Prandtl static probe inserted vertically from above (S1 p. 8).
#   S1 p. 9: readings are biased by the probe, which opens an upward bypass
#   channel for the gas; z = 0 was not measured for this reason.
""",
    "sim": "# S1 Fig. 1 -- SIMULATION (blue line): ORNL MFiX TFM, NOT a measurement.\n"
           + _COMMON + "# use: model-to-model cross-check only.\n",
}


if __name__ == "__main__":
    main(sys.argv[1])
