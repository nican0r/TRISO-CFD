#!/usr/bin/env python3
"""Prepare spouted-bed PIV frames: background image, background subtraction, masking.

Commands
  background  Make one background image.
      Window S (iPhone): from the run itself. The fountain balls move fast, so the
      per-pixel median of the run shows the fixed scenery without them. Make one per
      run; this also absorbs any small camera movement between runs.
      python3 piv_prep.py background run.MOV bg_run.png --median 10 --skip-start 1.5 --skip-end 1
      (Window W needs no background; see subtract below.)

  subtract    Subtract the background from every frame of a run, optionally
              apply a mask, and write the result as PNG frames ready for PIV.
      python3 piv_prep.py subtract run.MOV bg_S.png out_dir --balls dark --mask mask_S.png

      Window W: don't subtract. The bed covers the wall completely, so the empty-rig view shows
      only scenery behind the bed, and subtracting it punches holes where the wall balls move
      slowly (checked 2026-11-06: 23 % valid vectors subtracted vs 38 % raw). Use the raw
      pivcam export in PIVlab with its high-pass and CLAHE preprocessing.

      --balls dark    backlit, balls are dark silhouettes  -> out = background - frame
      --balls bright  window W: front-lit on black, balls are bright -> out = frame - background
      --balls both    window S as filmed 2026-11-05: balls are dark over the lamp and bright
                      over the black backdrop                  -> out = |frame - background|
      Every option gives bright balls on black, which PIV correlates best.

      --mask is a PNG the same size as the frames: white = masked (set to black),
      black = keep. Apply the same mask to the rendered simulation frames.

      iPhone options (window S):
      --pairs         The iPhone drops about 1 frame in 4 at "240 fps", so frame
                      spacing alternates between 4.17 and 8.33 ms. This writes only
                      frame pairs exactly one 1/240 s slot apart, as consecutive
                      files (00001 = pair 1 A, 00002 = pair 1 B, 00003 = pair 2 A ...)
                      for PIVlab's pairwise mode (1-2, 3-4, ...), plus pairs.csv with
                      each pair's times and dt. Use dt = 4.167 ms in PIVlab.
      --skip-start S  Ignore the first S seconds (phone shake from tapping record).
      --skip-end E    Ignore the last E seconds (tap to stop).

      python3 piv_prep.py subtract run.MOV bg_run.png run_S/ --balls both --mask mask_S.png \
          --pairs --skip-start 1.5 --skip-end 1

  mask        Turn a copy of the background with red-painted regions into a
              black/white mask (for editors without layers, e.g. macOS Preview).
      python3 piv_prep.py mask bg_S_marked.png mask_S.png

Input is either a video (read with ffmpeg, which must be on PATH) or a folder
of PNG frames such as a pivcam.py export. Frames are grayscale.
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height:stream_side_data=rotation:stream_tags=rotate",
         "-of", "json", path], capture_output=True, text=True, check=True)
    s = json.loads(out.stdout)["streams"][0]
    w, h = int(s["width"]), int(s["height"])
    rot = 0
    for sd in s.get("side_data_list", []):
        rot = int(float(sd.get("rotation", rot)))
    rot = int(float(s.get("tags", {}).get("rotate", rot)))
    if abs(rot) % 180 == 90:  # portrait clip: ffmpeg rotates on decode
        w, h = h, w
    return w, h


def times(path):
    """Presentation time [s] of every frame of a video, in display order."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "packet=pts_time", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.split()
    return np.array(sorted(float(x.strip(",")) for x in out if x.strip(",") not in ("", "N/A")))


_PASSTHROUGH = None


def passthrough_args():
    """ffmpeg arguments that keep every decoded frame (no dropping or duplicating):
    -fps_mode passthrough on ffmpeg 5.1+, where -vsync was deprecated (and later removed);
    -vsync 0 on older builds."""
    global _PASSTHROUGH
    if _PASSTHROUGH is None:
        h = subprocess.run(["ffmpeg", "-hide_banner", "-h", "full"], capture_output=True, text=True).stdout
        _PASSTHROUGH = ["-fps_mode", "passthrough"] if "fps_mode" in h else ["-vsync", "0"]
    return list(_PASSTHROUGH)


def frames(path):
    """Yield every frame (no dropping) as a float32 grayscale array.

    path is a video file (iPhone, window S) or a folder of PNG frames
    (pivcam.py export output, window W), read in name order."""
    if os.path.isdir(path):
        names = sorted(n for n in os.listdir(path) if n.lower().endswith(".png"))
        for n in names:
            yield np.asarray(Image.open(os.path.join(path, n)).convert("L"), np.float32)
        return
    w, h = probe(path)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path] + passthrough_args() +
                         ["-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    n = w * h
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w).astype(np.float32)
    p.wait()


def cmd_background(a):
    acc, k = None, 0
    ts = times(a.clip) if not os.path.isdir(a.clip) and (a.skip_start or a.skip_end) else None
    if a.median:
        st = [f.astype(np.uint8) for i, f in enumerate(frames(a.clip))
              if i % a.median == 0 and (ts is None or (ts[i] - ts[0] >= a.skip_start and ts[-1] - ts[i] >= a.skip_end))]
        if not st:
            sys.exit("No frames read. Check the file with ffprobe.")
        bg = np.median(np.array(st), axis=0)
        Image.fromarray(bg.astype(np.uint8)).save(a.out)
        print(f"{a.out}: per-pixel median of {len(st)} frames (every {a.median}th), {bg.shape[1]}x{bg.shape[0]} px")
        return
    for i, f in enumerate(frames(a.clip)):
        if ts is not None and (ts[i] - ts[0] < a.skip_start or ts[-1] - ts[i] < a.skip_end):
            continue
        acc = f if acc is None else acc + f
        k += 1
    if not k:
        sys.exit("No frames read. Check the file with ffprobe.")
    bg = acc / k
    Image.fromarray(np.clip(bg + 0.5, 0, 255).astype(np.uint8)).save(a.out)
    print(f"{a.out}: average of {k} frames, {bg.shape[1]}x{bg.shape[0]} px")


def cmd_subtract(a):
    bg = np.asarray(Image.open(a.background).convert("L"), np.float32)
    video = not os.path.isdir(a.clip)
    if (a.pairs or a.skip_start or a.skip_end) and not video:
        sys.exit("--pairs/--skip-start/--skip-end are for iPhone videos; pivcam frames are evenly spaced.")
    ts = times(a.clip) if video else None

    mask = None
    if a.mask:
        mask = np.asarray(Image.open(a.mask).convert("L")) > 127
        if mask.shape != bg.shape:
            sys.exit(f"Mask is {mask.shape[1]}x{mask.shape[0]} but frames are {bg.shape[1]}x{bg.shape[0]}.")
    os.makedirs(a.out_dir, exist_ok=True)

    def prep(f):
        d = {"dark": bg - f, "bright": f - bg, "both": np.abs(f - bg)}[a.balls]
        d = np.clip(d, 0, None)
        if mask is not None:
            d[mask] = 0
        return Image.fromarray(np.clip(d + 0.5, 0, 255).astype(np.uint8))

    def keep(i):
        return not video or (ts[i] - ts[0] >= a.skip_start and ts[-1] - ts[i] >= a.skip_end)

    k = 0
    rows = []
    prev = None                      # (index, time, prepared image) of the previous kept frame
    slot = 1 / 240
    for i, f in enumerate(frames(a.clip)):
        if f.shape != bg.shape:
            sys.exit("Frame size doesn't match the background. Same camera setup and orientation?")
        t = ts[i] if video else None
        if not keep(i):
            prev = None
            continue
        img = prep(f)
        if not a.pairs:
            k += 1
            img.save(os.path.join(a.out_dir, f"{k:05d}.png"))
            continue
        if prev is not None and prev[0] == i - 1 and round((t - prev[1]) / slot) == 1:
            prev[2].save(os.path.join(a.out_dir, f"{k + 1:05d}.png"))
            img.save(os.path.join(a.out_dir, f"{k + 2:05d}.png"))
            rows.append((k // 2 + 1, k + 1, k + 2, prev[1] - ts[0], t - ts[0], (t - prev[1]) * 1000))
            k += 2
        prev = (i, t, img)
    if a.pairs:
        with open(os.path.join(a.out_dir, "pairs.csv"), "w") as fh:
            fh.write("pair,file_a,file_b,t_a_s,t_b_s,dt_ms\n")
            for r in rows:
                fh.write(f"{r[0]},{r[1]:05d}.png,{r[2]:05d}.png,{r[3]:.5f},{r[4]:.5f},{r[5]:.3f}\n")
        print(f"{len(rows)} pairs (dt = 4.167 ms) written to {a.out_dir}; times in pairs.csv")
    else:
        print(f"{k} frames written to {a.out_dir}")



def cmd_mask(a):
    im = np.asarray(Image.open(a.marked).convert("RGB")).astype(int)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    # Strongly red pixels only. The background is grayscale (r ~ g ~ b), so it never qualifies;
    # the red - max(g, b) margin also catches antialiased shape edges.
    m = (r - np.maximum(g, b)) > 80
    Image.fromarray(np.where(m, 255, 0).astype(np.uint8)).save(a.out)
    print(f"{a.out}: {m.mean()*100:.1f} % of the frame masked, {m.shape[1]}x{m.shape[0]} px")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("background", help="average an empty-rig clip")
    b.add_argument("clip"); b.add_argument("out")
    b.add_argument("--skip-start", type=float, default=0.0, metavar="S")
    b.add_argument("--skip-end", type=float, default=0.0, metavar="E")
    b.add_argument("--median", type=int, metavar="N",
                   help="per-pixel median of every Nth frame instead of the mean (background from a run clip)")
    s = sub.add_parser("subtract", help="background-subtract (and mask) a run clip")
    s.add_argument("clip"); s.add_argument("background"); s.add_argument("out_dir")
    s.add_argument("--balls", choices=["dark", "bright", "both"], required=True)
    s.add_argument("--mask")
    s.add_argument("--pairs", action="store_true", help="iPhone: keep only pairs one 1/240 s slot apart")
    s.add_argument("--skip-start", type=float, default=0.0, metavar="S")
    s.add_argument("--skip-end", type=float, default=0.0, metavar="E")

    m = sub.add_parser("mask", help="red-painted background copy -> black/white mask")
    m.add_argument("marked"); m.add_argument("out")
    a = ap.parse_args()
    {"background": cmd_background, "subtract": cmd_subtract, "mask": cmd_mask}[a.cmd](a)


if __name__ == "__main__":
    main()
