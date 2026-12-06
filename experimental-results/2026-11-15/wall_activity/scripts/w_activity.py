"""Frame-to-frame pixel change in the window-W ROI (rotated coords x 330-970, y 730-1040).
Noise floor per intensity from the empty-rig background run (bg_W, 40 fps, nothing moving).
Writes <out>/<label>.npz with per-pair changed fraction (|d| > K sigma(I)) at lag 100 ms, and lag curves."""
import sys, json, numpy as np, os
W = os.path.expanduser(os.environ.get("WACT_DIR", "~/mnt/TRISO-CFD/experimental-data.nosync/2026-11-15/W"))
X0, Y0, WW, HH = map(int, os.environ.get("WACT_ROI", "330 730 640 310").split())
K = 5.0
def roi(a, i):
    H = a.shape[1]
    s = np.asarray(a[i, H - (X0 + WW):H - X0, Y0:Y0 + HH])     # raw rows <-> rotated cols, raw cols <-> rotated rows
    return np.rot90(s, -1).astype(np.float32)
def norm(f):                                                   # remove global brightness flicker
    return f * (100.0 / f.mean())
def noise_curve():
    a = np.load(f"{W}/20261115-122530_run_bg_W/frames.npy", mmap_mode="r")
    I, D = [], []
    for i in range(0, 78, 2):
        f0 = a[i].astype(np.float32); f1 = a[i + 1].astype(np.float32)
        f0 *= 100 / f0.mean(); f1 *= 100 / f1.mean()
        I.append(((f0 + f1) / 2).ravel()[::7]); D.append((f1 - f0).ravel()[::7])
    I = np.concatenate(I); D = np.concatenate(D)
    edges = np.arange(0, 260, 8); sig = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (I >= lo) & (I < hi)
        sig.append(1.4826 * np.median(np.abs(D[m])) if m.sum() > 500 else np.nan)
    sig = np.array(sig); c = (edges[:-1] + 4)
    ok = ~np.isnan(sig)
    return c[ok], np.maximum(sig[ok], 0.5)
if __name__ == "__main__":
    run, label, stride = sys.argv[1], sys.argv[2], int(sys.argv[3])
    out = os.path.expanduser("~/wact")
    c, s = np.array([0., 255.]), np.array([1., 1.])          # (noise curve unused: fixed threshold T)
    a = np.load(f"{W}/{run}/frames.npy", mmap_mode="r")
    nmax = int(sys.argv[4]) if len(sys.argv) > 4 else a.shape[0]
    idx = list(range(0, min(a.shape[0], nmax), stride))
    F = np.stack([norm(roi(a, i)) for i in idx])                # (n, HH, WW), 100 ms apart
    sig = lambda m: np.interp(m, c, s)
    T = float(os.environ.get("WACT_T", 12))                    # fixed threshold [DN], ~8x the per-pair noise sigma
    def changed(f0, f1):
        d = np.abs(f1 - f0); return float((d > T).mean()), float(1.4826 * np.median(d))
    frac100 = np.array([changed(F[k], F[k + 1]) for k in range(len(F) - 1)])
    lags = [1, 3, 10, 30, 100, 300]
    lagc = {}
    for L in lags:
        if L < len(F):
            ks = range(0, len(F) - L, max(1, (len(F) - L) // 60))
            lagc[L] = float(np.mean([changed(F[k], F[k + L])[0] for k in ks]))
    extra = {}
    if stride > 1:                                               # 40 fps run: 25 ms pairs too
        f25 = []
        for i in range(0, min(a.shape[0], nmax) - 1, 8):
            f25.append(changed(norm(roi(a, i)), norm(roi(a, i + 1)))[0])
        extra["frac25"] = np.array(f25)
    np.savez(f"{out}/{label}.npz", frac100=frac100, lags=np.array(list(lagc)), lagc=np.array(list(lagc.values())), **extra)
    f = frac100[:, 0]
    print(f"{label}: n={len(F)} pairs100: median changed {100*np.median(f):.2f}%  p90 {100*np.percentile(f,90):.2f}%  max {100*f.max():.2f}%  noise sigma {np.median(frac100[:,1]):.2f} DN | lag(s)->changed%: " +
          " ".join(f"{L/10:g}:{100*v:.1f}" for L, v in lagc.items()) + (f" | 25ms median {100*np.median(extra['frac25']):.2f}%" if extra else ""))
