"""Window S geometry for the spouted-bed PIV rig: column axis, bed surface, comparison window
and the cone-open mask, measured from each run's background image, video and hand-drawn column
mask. Used by piv_session.py. Lengths come in mm (params/piv_experiment.yaml) and are converted
with the run's px/mm; every frame position is found from the run's own column mask (the lip is
the mask's bottom edge), so nothing depends on where the rig sits in the frame.

Image convention: x to the right, y down (rows), px.

Axis. Below the lip the glass cone's outer silhouette is a pair of straight edges with dark
background on both sides; each is fitted with a straight line (outliers rejected) and the axis is
their bisector, x = axis_a * y + axis_b. Its tilt is the phone's roll (or the rig's lean).

Bed surface. Annulus balls at the cone wall barely move between frames (mm/s); balls landing on
the surface move at 0.1-0.5 m/s. The mean |frame difference| over a few seconds is high above the
surface and near zero in the packed bed, which also shows the ball lattice as texture (static
glare has neither). Per image column inside the cone, the surface is the first row below which
the motion stays low. Looking down into the cone, the surface where it meets the cone wall
nearest the camera (front) reads low by ~ r*tan(view angle); at the two ends of the surface line
the wall is side-on to the camera and the row is the true height on the axis plane. The bed
surface is the mean of the side rows that pass the checks (one if glare hides the other): where
the annulus surface meets the wall, its highest part, as the simulation's surface (95th percentile
of annulus parcel heights, params/piv_c26.yaml spout_map).

Window. As the simulation's spout map (src/post/piv_c26.py run_geometry): across the column from
-R_c to +R_c about the axis, from the bed surface up H = 2 R_c * nrow / ncol (the digitized C26
Fig. 4 experiment panel at 14 slpm).

Cone mask. Column mask + the cone interior (inside the cone silhouette by inset_mm, from below
the interface band down to the bed surface line), with the interface band (glass lip, tube end,
flare) masked from the column mask's bottom edge down by the band thickness (the last strong
horizontal edge in the background near the axis, at least band_min_mm).
"""
import json
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from piv_prep import passthrough_args


# ---- small filters (box passes, as in the 2026-11-09 measurements) -------------------------
def box(a, r, axis):
    """Mean over a window of 2r+1 along one axis (edges use the samples available)."""
    a = np.moveaxis(np.asarray(a, float), axis, 0)
    c = np.concatenate([np.zeros((1,) + a.shape[1:]), np.cumsum(a, 0)])
    n = a.shape[0]; i = np.arange(n)
    lo, hi = np.clip(i - r, 0, n), np.clip(i + r + 1, 0, n)
    out = (c[hi] - c[lo]) / (hi - lo).reshape((-1,) + (1,) * (a.ndim - 1))
    return np.moveaxis(out, 0, axis)


def smooth(a, r):
    for _ in range(3):                                   # three box passes ~ Gaussian
        a = box(box(a, r, 0), r, 1)
    return a


def grad_x(a):
    g = np.zeros_like(a); g[:, 1:-1] = (a[:, 2:] - a[:, :-2]) / 2
    return np.abs(box(g, 1, 0))


# ---- the column mask ---------------------------------------------------------------------
def column_open(mask_masked):
    """Largest connected open (unmasked) region of the hand-drawn column mask."""
    lab, n = ndimage.label(~mask_masked)
    if n == 0:
        raise ValueError("the column mask has no open area")
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
    return lab == (1 + int(np.argmax(sizes)))


def lip(open_col):
    """Lip row (median bottom edge of the open area over its central half), the open area's
    center column there and its width. Returns (lip_row, x_center, width, bottom_per_column)."""
    W = open_col.shape[1]
    cols = np.nonzero(open_col.any(0))[0]
    bottom = np.full(W, -1)
    bottom[cols] = [np.nonzero(open_col[:, x])[0].max() for x in cols]
    x0, x1 = cols.min(), cols.max()
    mid = cols[(cols > x0 + 0.25 * (x1 - x0)) & (cols < x1 - 0.25 * (x1 - x0))]
    lip_row = int(np.median(bottom[mid]))
    near = cols[bottom[cols] >= lip_row - 0.15 * (x1 - x0)]
    return lip_row, 0.5 * (near.min() + near.max()), float(near.max() - near.min()), bottom


# ---- video ----------------------------------------------------------------------------------
def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation:stream_tags=rotate",
                          "-of", "json", path], capture_output=True, text=True, check=True)
    s = json.loads(out.stdout)["streams"][0]
    w, h = int(s["width"]), int(s["height"]); rot = 0
    for sd in s.get("side_data_list", []):
        rot = int(float(sd.get("rotation", rot)))
    rot = int(float(s.get("tags", {}).get("rotate", rot)))
    return (h, w) if abs(rot) % 180 == 90 else (w, h)


def motion_texture(clip, t0, seconds, fps=240):
    """Per pixel over `seconds` of video from t0: mean |frame(k+1) - frame(k)| (motion) and mean
    |band-pass| (ball-scale texture, every 4th frame); plus the first frame."""
    w, h = probe(clip); n = int(seconds * fps)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(t0), "-i", clip] + passthrough_args() +
                         ["-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         stdout=subprocess.PIPE)
    mot, tex = np.zeros((h, w)), np.zeros((h, w))
    prev, k, i, nt, first = None, 0, 0, 0, None
    while True:
        buf = p.stdout.read(w * h)
        if len(buf) < w * h:
            break
        f = np.frombuffer(buf, np.uint8).reshape(h, w).astype(np.float32)
        if i % 4 == 0:
            tex += np.abs(box(box(f, 1, 0), 1, 1) - box(box(f, 5, 0), 5, 1)); nt += 1
        if prev is None:
            first = f
        else:
            mot += np.abs(f - prev); k += 1
        prev = f; i += 1
    p.wait()
    if k == 0:
        raise RuntimeError(f"{clip}: no frames read")
    return mot / k, tex / nt, first


# ---- axis -----------------------------------------------------------------------------------
def _first_edge(gr, br, xs, side, dark):
    xs = [x for x in xs if 3 <= x < len(gr) - 4]
    if not xs:
        return None
    seg = gr[min(xs):max(xs) + 1]; thr = 0.4 * seg.max()
    for x in xs:
        if gr[x] > thr and gr[x] >= gr[x - 3:x + 4].max():
            out = br[max(x - 25, 0)] if side == "L" else br[min(x + 25, len(br) - 1)]
            return x if out < dark else None
    return None


def _robust_line(Y, X):
    keep = np.ones(len(Y), bool)
    for _ in range(6):
        c = np.polyfit(Y[keep], X[keep], 1)
        r = X - np.polyval(c, Y); sd = 1.4826 * np.median(np.abs(r[keep])) + 0.7
        keep = np.abs(r) < 2.5 * sd
    return c, keep


def cone_axis(bg, rows, x_center, half_scan, dark):
    """Straight lines x = c[0]*y + c[1] through the cone's outer silhouette edges (scanned inward
    from x_center +- half_scan) and their bisector (the axis)."""
    b = smooth(bg, 1); g = grad_x(b); W = bg.shape[1]
    xl0 = int(max(25, x_center - half_scan)); xr0 = int(min(W - 26, x_center + half_scan))
    L, R = [], []
    for y in rows:
        gr = g[y - 4:y + 5].mean(0); br = b[y - 4:y + 5].mean(0)
        xl = _first_edge(gr, br, list(range(xl0, int(x_center))), "L", dark)
        xr = _first_edge(gr, br, list(range(xr0, int(x_center), -1)), "R", dark)
        if xl: L.append((y, xl))
        if xr: R.append((y, xr))
    if len(L) < 5 or len(R) < 5:
        raise RuntimeError(f"cone silhouette not found (left {len(L)}, right {len(R)} rows); "
                           "check spout_window.dark and the lighting below the lip")
    L, R = np.array(L, float), np.array(R, float)
    cl, kl = _robust_line(L[:, 0], L[:, 1]); cr, kr = _robust_line(R[:, 0], R[:, 1])
    return (cl + cr) / 2, cl, cr, L[kl], R[kr]


def column_axis(bg, open_col, lip_row, scale, rows_mm, half_angle_deg, cone_rows_mm, cone_band):
    """Axis from the column tube instead of the cone (for a bright background beside the cone, where
    cone_axis's first-edge search fails): per row above the lip, the tube's two outer silhouette edges
    (half-way between the dark wall and the background just outside it), their robust lines and the
    bisector. The cone's outer silhouette is then the pair of lines at +-half_angle_deg to the axis,
    each offset fitted to the strongest mean |d/dx| along it over cone_rows_mm below the lip, within
    cone_band (fractions of the tube's outer width) of the axis at the lip. Same returns as cone_axis."""
    b = smooth(bg, 1); W = bg.shape[1]
    cols = np.nonzero(open_col[lip_row - 5])[0]
    o0, o1 = int(cols.min()), int(cols.max())
    Lp, Rp = [], []
    for y in range(int(lip_row - rows_mm[1] * scale), int(lip_row - rows_mm[0] * scale), 8):
        pr = b[y - 4:y + 5].mean(0)
        for side, lo, hi, out in (("L", o0 - 70, o0 + 5, -1), ("R", o1 - 5, o1 + 70, 1)):
            lo, hi = max(lo, 45), min(hi, W - 45)
            xm = lo + int(np.argmin(pr[lo:hi])); half = 0.5 * (pr[xm] + pr[xm + 40 * out]); x = xm
            while 0 < x < W - 1 and pr[x] < half:
                x += out
            xa = x - out; f0, f1 = pr[xa], pr[x]
            xe = xa + (half - f0) / (f1 - f0) * (x - xa) if f1 != f0 else float(x)
            (Lp if side == "L" else Rp).append((y, xe))
    Lp, Rp = np.array(Lp, float), np.array(Rp, float)
    tl, _ = _robust_line(Lp[:, 0], Lp[:, 1]); tr, _ = _robust_line(Rp[:, 0], Rp[:, 1])
    ax = (tl + tr) / 2
    width = np.polyval(tr, lip_row) - np.polyval(tl, lip_row)
    t = np.tan(np.radians(half_angle_deg)); g = grad_x(b)
    ys = np.arange(int(lip_row + cone_rows_mm[0] * scale), int(lip_row + cone_rows_mm[1] * scale))
    xa_y = np.polyval(ax, ys)
    best = {}
    for side, sgn in (("L", -1), ("R", 1)):
        sc = []
        for d in np.arange(cone_band[0] * width, cone_band[1] * width, 0.5):
            xs = np.round(xa_y + sgn * (d - (ys - lip_row) * t)).astype(int)
            ok = (xs > 1) & (xs < W - 2)
            sc.append((g[ys[ok], xs[ok]].mean() if ok.any() else 0.0, d))
        best[side] = max(sc)[1]
    cl = np.array([ax[0] + t, ax[1] - best["L"] - lip_row * t])
    cr = np.array([ax[0] - t, ax[1] + best["R"] + lip_row * t])
    L = np.array([(y, np.polyval(cl, y)) for y in ys[::8]]); R = np.array([(y, np.polyval(cr, y)) for y in ys[::8]])
    return ax, cl, cr, L, R


def find_axis(bg, open_col, lip_row, xc, width, scale, s):
    """cone_axis (default) or column_axis (spout_window.axis_from: column)."""
    if s.get("axis_from", "cone") == "column":
        return column_axis(bg, open_col, lip_row, scale, s["column_rows_mm"], s["cone_half_angle_deg"],
                           s["cone_rows_mm"], s["cone_band"])
    y_from = int(lip_row + s["band_skip_mm"] * scale)
    return cone_axis(bg, range(y_from, bg.shape[0] - 20, 8), xc, s["cone_scan_half_width"] * width, s["dark"])


# ---- bed surface ----------------------------------------------------------------------------
def surface_line(mot, tex, ax, cl, cr, y_from, ref_rows, motion_frac, tex_frac, run_px):
    """Per image column inside the cone: first row below y_from under which the motion stays below
    motion_frac x the fountain's level for run_px rows, with ball texture just below
    (> tex_frac x the fountain's) and motion just above."""
    m = smooth(mot, 3); t = smooth(tex, 3)
    yr0, yr1 = ref_rows
    xa = int(np.polyval(ax, yr0))
    ref_m = np.median(m[yr0:yr1, xa - 120:xa + 120]); ref_t = np.median(t[yr0:yr1, xa - 120:xa + 120])
    H = m.shape[0]; pts = []
    for x in range(0, m.shape[1], 4):
        low = m[y_from:H, x] < motion_frac * ref_m
        if low.size < run_px:
            continue
        run = np.convolve(low.astype(int), np.ones(run_px, int), "valid")
        hit = np.nonzero(run == run_px)[0]
        if not hit.size:
            continue
        y = y_from + int(hit[0])
        inside = np.polyval(cl, y) + 12 < x < np.polyval(cr, y) - 12
        textured = np.median(t[y + 5:y + 5 + run_px, x]) > tex_frac * ref_t
        moving_above = np.median(m[max(y - run_px, 0):y, x]) > 2 * motion_frac * ref_m
        if inside and textured and moving_above:
            pts.append((x, y))
    return np.array(pts, float).reshape(-1, 2)


def drop_isolated(pts, dx=32, dy=20):
    """Keep points that continue the surface line: at least two other points within dx columns,
    whose median row is within dy rows."""
    keep = []
    for i, (x, y) in enumerate(pts):
        nb = (np.abs(pts[:, 0] - x) <= dx) & (np.arange(len(pts)) != i)
        keep.append(nb.sum() >= 2 and abs(np.median(pts[nb, 1]) - y) <= dy)
    return pts[np.array(keep, bool)] if len(pts) else pts


def surface_rows(pts, ax, cl, cr, side_px, min_u, max_rise_px):
    """Front row: median surface row within 15 % of the half width of the axis. Side rows: median
    of the surface rows within side_px of the outermost point on each side, accepted when that
    stretch lies beyond min_u of the half width (at the wall) and 0 to max_rise_px above the
    front row (more means the line ran up the glass)."""
    pts = drop_isolated(pts)
    if len(pts) == 0:
        return np.nan, {s: (np.nan, 0, np.nan, False) for s in "LR"}, pts
    x, y = pts[:, 0], pts[:, 1]
    x0 = np.polyval(ax, y); half = (np.polyval(cr, y) - np.polyval(cl, y)) / 2
    u = (x - x0) / half
    c = np.abs(u) < 0.15
    front = float(np.median(y[c])) if c.any() else np.nan
    sides = {}
    for name, sel in (("L", u < 0), ("R", u > 0)):
        if sel.sum() < 3:
            sides[name] = (np.nan, 0, np.nan, False); continue
        xs, ys, us = x[sel], y[sel], np.abs(u[sel])
        edge = xs.min() if name == "L" else xs.max()
        near = np.abs(xs - edge) <= side_px
        uu = float(np.median(us[near])); row = float(np.median(ys[near]))
        rise = front - row
        sides[name] = (row, int(near.sum()), uu,
                       bool(near.sum() >= 2 and uu > min_u and 0 <= rise <= max_rise_px))
    return front, sides, pts


# ---- one run --------------------------------------------------------------------------------
def measure_run(run, clip, bg, mask_masked, scale, P, R_c, H_mm, grid):
    """Axis, bed surface and window of one window S run. Returns (row dict, overlay image)."""
    s = P["spout_window"]
    open_col = column_open(mask_masked)
    lip_row, xc, width, _ = lip(open_col)
    Hh = bg.shape[0]
    y_from = int(lip_row + s["band_skip_mm"] * scale)
    ax, cl, cr, L, R = find_axis(bg, open_col, lip_row, xc, width, scale, s)
    mot, tex, frame = motion_texture(clip, s["motion_t0_s"], s["motion_s"])
    ref_rows = (max(0, int(lip_row - s["ref_height_mm"] * scale)), int(lip_row))
    if "ref_rows_mm" in s:          # reference rows given relative to the lip (mm, positive = below it)
        ref_rows = tuple(int(lip_row + v * scale) for v in s["ref_rows_mm"])
    pts = surface_line(mot, tex, ax, cl, cr, y_from, ref_rows, s["motion_frac"], s["tex_frac"],
                       max(3, int(round(s["run_mm"] * scale))))
    front, sides, pts = surface_rows(pts, ax, cl, cr, s["side_mm"] * scale, s["side_min_u"],
                                     s["max_rise_mm"] * scale)
    valid = [v for v, n_, uu, ok in sides.values() if ok]
    y_bot = float(np.mean(valid)) if valid else float("nan")
    roll = float(np.degrees(np.arctan(ax[0])))
    row = dict(
        run=run, px_per_mm=f"{scale:.3f}", axis_a=f"{ax[0]:.6f}", axis_b=f"{ax[1]:.2f}",
        roll_deg=f"{roll:.2f}", bed_surface_row=f"{y_bot:.1f}",
        window_top_row=f"{y_bot - H_mm * scale:.1f}", R_c_mm=f"{R_c:.2f}", H_mm=f"{H_mm:.2f}",
        grid_nrow=grid[0], grid_ncol=grid[1],
        side_row_L=f"{sides['L'][0]:.1f}", side_used_L=int(sides['L'][3]),
        side_row_R=f"{sides['R'][0]:.1f}", side_used_R=int(sides['R'][3]),
        front_row=f"{front:.1f}", front_minus_side_mm=f"{(front - y_bot) / scale:.2f}",
        surface_points=len(pts), lip_row=lip_row, clip=str(clip))
    im = overlay(frame, ax, cl, cr, L, R, pts, sides, front, y_bot, R_c, H_mm, scale,
                 f"{run}: roll {roll:.1f} deg, bed surface row {y_bot:.0f}, window {2 * R_c:.1f} x {H_mm:.1f} mm")
    return row, im


def overlay(frame, ax, cl, cr, L, R, pts, sides, front, y_bot, R_c, H_mm, scale, text):
    im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGB"); d = ImageDraw.Draw(im)
    Hh = frame.shape[0]
    for P_ in (L, R):
        for yy, xx in P_:
            d.ellipse((xx - 4, yy - 4, xx + 4, yy + 4), outline=(255, 80, 80), width=2)
    for cc in (cl, cr):
        d.line([(np.polyval(cc, 0.75 * Hh), 0.75 * Hh), (np.polyval(cc, Hh), Hh)], fill=(255, 220, 0), width=2)
    d.line([(np.polyval(ax, 0), 0), (np.polyval(ax, Hh), Hh)], fill=(0, 200, 255), width=2)
    for xx, yy in pts:
        d.ellipse((xx - 3, yy - 3, xx + 3, yy + 3), fill=(0, 255, 0))
    for nm, cc in (("L", cl), ("R", cr)):
        v, n, uu, ok = sides[nm]
        if v == v:
            xe = np.polyval(cc, v)
            d.line([(xe - 60, v), (xe + 60, v)], fill=(255, 0, 255) if ok else (128, 128, 128), width=4)
    if front == front:
        xf = np.polyval(ax, front); d.line([(xf - 40, front), (xf + 40, front)], fill=(255, 128, 0), width=4)
    if y_bot == y_bot:                                   # the window, rotated with the roll
        th = np.arctan(ax[0]); x0 = np.polyval(ax, y_bot)
        t = np.array([-R_c, R_c, R_c, -R_c, -R_c]) * scale
        s = np.array([0, 0, H_mm, H_mm, 0]) * scale
        d.line(list(zip(x0 + t * np.cos(th) - s * np.sin(th), y_bot - t * np.sin(th) - s * np.cos(th))),
               fill=(255, 255, 255), width=3)
    d.text((20, 20), text, fill=(255, 255, 0))
    return im


def cone_mask(bg, mask_masked, scale, window_row, P):
    """Column mask + cone interior, interface band masked. window_row: the spout_window.csv row.
    Returns (mask: True = masked, check image, info dict)."""
    s, c = P["spout_window"], P["cone_mask"]
    H, W = bg.shape
    open_col = column_open(mask_masked)
    lip_row, xc, width, bot_all = lip(open_col)
    ax, cl, cr, _, _ = find_axis(bg, open_col, lip_row, xc, width, scale, s)
    y_bot = float(window_row["bed_surface_row"]); th = np.arctan(float(window_row["axis_a"]))
    x0 = np.polyval(ax, y_bot)

    # band thickness near the axis: last strong horizontal edge below the column mask's bottom edge
    b = smooth(bg, 1)
    gy = np.zeros_like(b); gy[1:-1] = np.abs(b[2:] - b[:-2]) / 2
    search = int(c["band_search_mm"] * scale); samples = []
    for x in range(0, W, 8):
        bot = bot_all[x]
        if bot < lip_row - 10 * scale or abs(x - np.polyval(ax, bot)) > c["axis_band_mm"] * scale:
            continue
        e = gy[bot:min(bot + search, H), max(x - 6, 0):x + 7].mean(1)
        if e.size < 10:
            continue
        thr = c["band_edge_frac"] * e.max()
        strong = [i for i in range(2, e.size - 2) if e[i] > thr and e[i] >= e[i - 2:i + 3].max()]
        if strong:
            samples.append(strong[-1])
    measured = int(np.median(samples)) + int(round(c["band_margin_mm"] * scale)) if samples else 0
    band = max(measured, int(round(c["band_min_mm"] * scale)))

    yy, xx = np.mgrid[0:H, 0:W]
    cols = np.nonzero(bot_all >= lip_row - 10 * scale)[0]            # columns reaching the lip
    bottom = np.interp(np.arange(W), cols, bot_all[cols])
    band_lo = bottom + band
    inset = c["inset_mm"] * scale
    cone = ((xx > np.polyval(cl, yy) + inset) & (xx < np.polyval(cr, yy) - inset)
            & (yy > band_lo[None, :]) & (yy > lip_row - 10 * scale)
            & (yy <= y_bot - (xx - x0) * np.tan(th)))                   # above the bed surface line
    open_new = open_col | cone
    masked = ~open_new

    rgb = np.stack([bg] * 3, -1).astype(float)
    rgb[masked] = 0.55 * rgb[masked] + 0.45 * np.array([255, 0, 0])
    band_px = ((yy > bottom[None, :]) & (yy <= band_lo[None, :]) & masked
               & (xx > np.polyval(cl, yy)) & (xx < np.polyval(cr, yy)))
    rgb[band_px] = 0.5 * rgb[band_px] + 0.5 * np.array([255, 200, 0])
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.text((20, 20), f"red = masked, yellow = interface band ({band} px), clear = analysed", fill=(255, 255, 0))

    # PIV-grid check: the band must separate the column from the cone (no fill across it)
    rr, cc_ = np.nonzero(open_new)
    step = 24
    ys = np.arange(rr.min() + step, rr.max(), step); xs = np.arange(cc_.min() + step, cc_.max(), step)
    G = open_new[np.ix_(ys, xs)]; lab, _ = ndimage.label(G)
    above = set(lab[ys < lip_row - 20][lab[ys < lip_row - 20] > 0].ravel())
    below = set(lab[ys > lip_row + band + 20][lab[ys > lip_row + band + 20] > 0].ravel())
    info = dict(band_px=band, band_measured_px=measured, band_mm=band / scale, lip_row=lip_row,
                open_before=float(open_col.mean()), open_after=float(open_new.mean()),
                separated=not (above & below))
    return masked, im, info
