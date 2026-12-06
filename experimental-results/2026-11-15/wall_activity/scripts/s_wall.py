"""Front-wall (glass-contact layer) velocity from the 240 fps spout clips: the cone below the bed surface.
Patch: rows bs+12..bs+108 (1-9 mm below the surface), cols xc-112..xc-16 (left of the axis, clear of the
static reflection band). Per pair: high-pass (patch - 9x9 box blur), Hann window, phase correlation,
Gaussian 3-point subpixel peak. Vertical image displacement, downward positive -> down-wall speed
v_img / cos(29.8 deg) / px_per_mm. Lags: 6 frames (25 ms, every 6) and 24 frames (100 ms, every 24).
usage: s_wall.py LABEL CLIP T0 DUR BS XC PXMM  -> appends to ~/wact/S_<LABEL>.npz (chunked by T0)"""
import sys, subprocess, numpy as np, os
lab, clip, t0, dur, bs, xc, pxmm = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), float(sys.argv[7])
FPS, N = 240.0, 96
Y, X = int(round(bs)) + 12, int(round(xc)) - 112
cmd = ["ffmpeg", "-loglevel", "error", "-ss", f"{t0}", "-t", f"{dur}", "-i", clip,
       "-vf", f"crop={N}:{N}:{X}:{Y},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
raw = subprocess.run(cmd, capture_output=True, check=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, N, N).astype(np.float32)
def hp(f):
    c = np.pad(f, 4, mode="edge").cumsum(0).cumsum(1); c = np.pad(c, ((1, 0), (1, 0)))
    b = (c[9:, 9:] - c[:-9, 9:] - c[9:, :-9] + c[:-9, :-9]) / 81.0
    return (f - b)
win = np.outer(np.hanning(N), np.hanning(N)).astype(np.float32)
G = np.fft.rfft2(np.stack([hp(f) for f in F]) * win)
def shift(a, b):
    R = G[a].conj() * G[b]; R /= np.abs(R) + 1e-9
    r = np.fft.fftshift(np.fft.irfft2(R, s=(N, N)))
    i, j = np.unravel_index(np.argmax(r), r.shape)
    def sp(m, c, p):
        m, c, p = [np.log(max(v, 1e-6)) for v in (m, c, p)]; d = 2 * (m + p - 2 * c); return 0.0 if d == 0 else (m - p) / d
    dy = i - N // 2 + sp(r[i - 1, j], r[i, j], r[(i + 1) % N, j]); dx = j - N // 2 + sp(r[i, j - 1], r[i, j], r[i, (j + 1) % N])
    return dy, dx, float(r[i, j])
k = 1.0 / np.cos(np.radians(29.8)) / pxmm                       # px -> mm along the wall
out = {}
for L in (6, 24):
    s = np.array([shift(a, a + L) for a in range(0, len(F) - L, L)])
    out[f"v{L}"] = s[:, 0] * k * FPS / L                         # mm/s, down-wall positive
    out[f"pk{L}"] = s[:, 2]; out[f"t{L}"] = t0 + np.arange(len(s)) * L / FPS
fn = os.path.expanduser(f"~/wact/S_{lab}.npz")
if os.path.exists(fn) and t0 > 0:
    old = dict(np.load(fn))
    if old["t6"][-1] < t0:
        out = {key: np.r_[old[key], out[key]] for key in out}
np.savez(fn, **out)
v = out["v6"]
print(f"{lab} t0={t0}: {len(F)} frames; 25ms: median {np.median(v):.2f} mm/s, mean {v.mean():.2f}, |v|>2: {100*(np.abs(v)>2).mean():.0f}%; 100ms mean {out['v24'].mean():.2f}")
