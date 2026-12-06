# Spouted-Bed PIV: Setup, Run and Processing Checklist

60 g of 0.8 mm 304 SS balls · compressed air (oil-free compressor with tank, filtered) · 3–30 LPM air rotameter · iPhone 240 fps slo-mo (window S) · Raspberry Pi camera with `pivcam.py` (window W) · processing with `src/experiment/piv_session.py` + MATLAB (`src/experiment/README.md`).
Record everything in the log workbook (Google Sheet `spouted-bed-piv-experiment-log`). **✋ marks a manual step or a check the pipeline can't do for you.**

Revision 2026-11-09: compressed air instead of N₂, level camera at rim height, rig checked for lean, cone region analysed (interface band masked), one-command processing, longer wall recordings. Replaces the 2026-11-06 checklist.

| | Window S (spout/fountain) | Window W (bed wall) |
|---|---|---|
| Camera | iPhone, slo-mo 1080p 240 fps | Raspberry Pi camera, 1640×1232 at 10 fps (20 fps at OS), fixed exposure and gain |
| What must be in frame | the column wall to wall; the bed surface where it meets the cone wall on **both** sides; ≥ 10 mm of the cone's outer edges below the lip, against a dark background on **both** sides; the column up to at least 50 mm above the bed surface (the comparison window is 46.4 mm tall); the fountain top too, if the zoom allows | ≈ 20 mm of the cone wall facing the camera, centered at z ≈ 16 mm |
| Lighting | backlight behind the column; dark background beside the cone below the lip | ±45° front lights + black backdrop |
| Mount | locked phone mount on mark S, **level, square to the rig, lens at rim height** | Pi mount on mark W |

## A. One-time preparation (and after any change to the rig)

- [ ] Measurements → **Apparatus** sheet (rim depth, cone OD at two marked depths, orifice ≈ 2.7 mm)
- [ ] Clean ≈ 32,000 balls in IPA and dry them; gloves from here on
- [ ] Weigh 100 balls ×3, micrometer 10 balls → **Particles** sheet
- [ ] Weigh out the 60.00 ± 0.05 g charge into a labelled jar
- [ ] Outlet cap (with mesh) and nozzle retainer printed; W grid patch (paper) and S calibration grid ready
- [ ] Compressor: oil-free, with a tank and pressure switch; set it away from the camera mounts, on a rubber pad (vibration)
- [ ] Exhaust to outdoors / hood / fan for the dust the fountain throws out (the asphyxiation hazard and O₂ monitor went away with the N₂)
- [ ] **New phone mount:** rigid, lockable, with a spirit level on the phone; marks on the bench for its position
- [ ] Check whether the phone's slo-mo works with optical zoom (telephoto lens). If it does, plan to mount the phone ≈ 50 cm away and zoom in (less depth-scale error: ±5 % instead of ±12–15 % at ≈ 19 cm). Digital zoom doesn't help (it only crops)
- [ ] Antistatic: grounding strap or antistatic wipe for the acrylic tube (balls stuck to the wall on 2026-11-05)

## B. Assembly

- [ ] Clamp the funnel stem; fit the nozzle (2 greased O-rings), seat the flange, fit the retainer
- [ ] Plumbing: tee from the rotameter side branch, straight vertical tube up to the nozzle barb, catch leg (≈ 10 cm, valve closed) below; clamp every barb
- [ ] Air train: compressor tank → regulator (20–30 psig) → filter (water and oil) → shut-off → needle valve → rotameter (vertical) → nozzle tee. Same order as with N₂, so the rotameter correction is unchanged
- [ ] Stand the acrylic tube on the rim; clamp it snug against sideways movement
- [ ] Concentricity: overhang ≈ 1.5 mm at 0/90/180/270°, within 0.3 mm; no rocking
- [ ] ✋ **Plumb check (the 2026-11-05 rig leaned ≈ 4°):** spirit level on the tube in two directions **and** on the cone's lip; nozzle square in the throat. Within 0.5°. Log it in the **Sessions** notes
- [ ] Mesh cap on; exhaust hose connected

## C. Session start → **Sessions** sheet

- [ ] Compressor on and up to pressure (tank cycling normally); drain the filter bowl; exhaust running
- [ ] Log room T, RH, P_baro
- [ ] Lift the tube; clean cone, tube and end faces with IPA; re-seat; recheck concentricity and plumb
- [ ] Antistatic treatment of the tube
- [ ] Float at zero with the needle valve shut
- [ ] Leak check: soap solution on the nozzle, barbs and rotameter fittings at full scale (not the cone–tube joint); plugged-outlet test, the float must drop to zero
- [ ] Empty the catch leg into a cup; weigh and return the balls to the charge

**Camera checks: the rig must be empty (no balls) for everything below. Once a camera is set, don't move it or change the lights for the rest of the session:** the grid, backgrounds and masks are only valid for that exact setup. Lights flicker-free, 100 % if they dim by PWM.

Window S (iPhone, slo-mo 1080p 240 fps, HDR off):
- [ ] Backlight on. ✋ **Glare:** look at both column walls and both sides of the cone in the live view. Move or diffuse the lights until neither wall shows a bright stripe (on 2026-11-05 the right-wall glare hid the bed surface in 7 of 9 runs and a stripe near the left wall gave no data)
- [ ] ✋ **Background beside the cone (below the lip) must be dark on both sides:** the pipeline finds the column axis from the cone's outer edges against it (`spout_window.dark` = 110 in `params/piv_experiment.yaml`). No tubing or clamps there
- [ ] Phone on mark S: **level** (spirit level, roll and pitch 0), lens at the height of the rim (z ≈ 50 mm), square to the rig; framing as in the table above; AE/AF lock; lock the mount
- [ ] Record 2 s flicker clip; run `flicker_check.py`; must be < 2 %
- [ ] Calibration grid on the axis plane, spanning the column **and the cone below the lip**; record 1 s → `grid_S.png`. ✋ Scale (px/mm) on the column part → **Sessions** AA/AB/AC; also note the scale in the cone part (seen through the glass it differs; not yet used by the pipeline)

Window W (Pi camera; commands on the Pi over SSH from the Mac):
- [ ] Front lights at ±45° and black backdrop; Pi on mark W; lens hood on; overhead lights off
- [ ] `ssh nelson@pivcam.local`, then `tmux new -s piv` (if the connection drops: `ssh` back in and `tmux attach -t piv`; a recording keeps going)
- [ ] Free space on the Pi's SD card: `df -h ~` (the **Avail** column). Each 2 min W run at 10 fps writes ≈ 2.4 GB (≈ 3.6 GB for 90 s at 20 fps); you need at least the session's total plus ≈ 2 GB spare. If short, copy earlier runs to the Mac (section H) and delete them from the Pi
- [ ] Aim and focus with the live stream (VLC on the Mac at `tcp://pivcam.local:8888`), Ctrl-C when done:
  ```
  rpicam-vid -t 0 --mode 1640:1232:10 --width 1640 --height 1232 --framerate 10 \
    --shutter 4000 --gain 4 --awb indoor --denoise cdn_off --sharpness 0 \
    --inline --listen -o tcp://0.0.0.0:8888
  ```
- [ ] `CAM="--size 1640x1232 --fps 10 --exposure-us 4000 --gain 4"` and `CAM_OS="--size 1640x1232 --fps 20 --exposure-us 4000 --gain 4"` (log any change in the **Sessions** notes). 10 fps gives the same 100 ms frame spacing as the stride 4 used at 40 fps on 2026-11-05, at a quarter of the size; OS moves faster and gets 20 fps. `pivcam.py` holds a whole recording in RAM before writing it (1640×1232 is ≈ 2 MB per frame), so keep each recording under ≈ 4 GB
- [ ] Lighting and flicker: `python3 pivcam.py test --label light_W $CAM` → flicker < 2 %, 0 dropped frames, `brightness_mean` ≈ 80–150, `saturated_pct` ≈ 0
- [ ] W grid patch against the wall at the z ≈ 16 mm mark: `python3 pivcam.py test --label calib_W $CAM`; remove the patch. ✋ Scale from its `frame_mid.png` along the wall → **Sessions** AG; ✋ the patch's pixel box → the session file's `roi_xywh`
- [ ] Background: `python3 pivcam.py record --label bg_W --flow 0 --seconds 2 $CAM --note "empty rig background"`

## D. Load the bed (only after all of section C)

- [ ] Set ≈ 15–20 LPM indicated (never below ≈ 4 LPM once balls are in)
- [ ] Pour the 60 g charge down the tube in 3–4 portions over ≈ 20 s
- [ ] No balls resting at the rim or interface; tube still seated; still plumb

## E. Minimum spouting flow → **Qms sweeps** sheet

Done on 2026-11-03 with N₂ (Q_ms ≈ 23.6 LPM N₂, 22.7 indicated). **Repeat one sweep for the switch to air and after any change to the rig** (re-seated or straightened tube, nozzle refit). Expected with air: ≈ 23.2 LPM air, which is again ≈ 22.7 on the rotameter (with an air-scale rotameter, the gas change cancels: no N₂ correction, and air's 3.4 % higher density lowers Q_ms by ≈ 1.7 %, the √ρ scaling used for Ar → N₂):
- [ ] From full scale (30 indicated), step **down** 1 LPM; hold 30 s; log indicated flow, T, P_baro, regime; Q_ms,down = lowest "Stable spout"
- [ ] Step **up** from ≈ 0.7 × Q_ms,down until a sustained fountain appears (Q_ms,up)
- [ ] ✋ If Q_ms,exp moved by more than ≈ 0.5 LPM, take the new rotameter settings from the **Summary** sheet

## F. Test runs → **Run log** sheet

| Run ID | Condition | Target (LPM air, corrected) | Set rotameter to |
|---|---|---|---|
| MS | 1.05 × Q_ms | ≈ 24.3 | ≈ 24 (23.8) |
| IS | 1.18 × Q_ms | ≈ 27.3 | ≈ 26.5 |
| OS | full scale (≈ 1.34 × Q_ms) | ≈ 31.1 | 30 |

Targets assume Q_ms ≈ 23.2 LPM air; if the section E sweep gives a different Q_ms, take the settings from the **Summary** sheet. ✋ In the log workbook, the gas is set per session: put `air` in **Sessions** column AK for each air session and fill in the Session ID on every sweep and run row (rows inherit their session's gas; a row with no session counts as N₂). Leave `Rotameter!E17` at the N₂ value. Choose the gas Summary shows in `Summary!C2`. Number the air Q_ms sweeps from 4.

3 replicates each, **in randomized order** (record the seed), so flow drift spreads over the conditions. Recording lengths: window S **30 s every run** (the maps converge within 15 s; 30 s averages over the fountain's slow wandering and keeps the averaging window the same for every run); window W **2 min at MS and IS, 60–90 s at OS** (the compressor tank gives ≈ 2:30 of flow before the compressor restarts, and its vibration spoils both cameras; at the low flows the wall velocity wanders over several seconds, so expect ≈ ±10–15 % per 2 min run). Pilot first: at IS, record two 2 min W clips with one compressor refill between them (flow left on); if their mean wall speeds agree within ≈ 10 %, 2 min is enough. If not, record two 2 min clips per MS/IS run and pool them (camera untouched between clips).

For each run:
- [ ] Set the flow with the needle valve, approaching from below
- [ ] ✋ Let the bed settle **while the compressor refills the tank** (≥ 2 min at the new flow; vibration doesn't matter yet). When the compressor cuts out, log the float reading and start the recording **at once**: the full tank gives ≈ 2:30. Never record while the compressor runs
- [ ] Window W: in the Pi's tmux window (run ID from the Run log; flow = the float's actual reading):
  ```
  python3 pivcam.py record --label <run ID>_W --flow <indicated reading> --seconds 120 $CAM --note "<regime>"
  ```
  At OS: `python3 pivcam.py record --label <run ID>_W --flow <indicated reading> --seconds 90 $CAM_OS --note "<regime>"`
- [ ] Window S: during the Pi's 3 s countdown, start the iPhone slo-mo; record 30 s, then stop it (the Pi keeps going). Don't trim or edit the clip on the phone: that writes an extra IMG_E file the pipeline doesn't use
- [ ] ✋ Log the float reading **at the end** of the W recording too (drift between start and end > 0.3 LPM: note it, consider repeating)
- [ ] Check the Pi's printout: 0 dropped frames; note the run folder name
- [ ] Log indicated flow (start/end), float oscillation, room T, file names (iPhone clip, Pi folder), regime, fountain height, interface/seating checks
- [ ] Phone and mount untouched between runs (if either moved, note it: that run needs its own mask, section I)

## G. Shutdown

- [ ] With gas still flowing at ≈ 15 LPM, vacuum the bed out through the top (mesh catch)
- [ ] Close the needle valve and the shut-off; switch the compressor off; vent the regulator; drain the tank and filter bowl
- [ ] Empty the catch leg; combine all recovered balls; reweigh the charge (top up if loss > 1 %)

## H. Data transfer (after the session)

- [ ] Export unedited slo-mo originals (Image Capture, or AirDrop with "All Photos Data")
- [ ] `ffprobe` each: ≈ 240 fps; re-export any that fail
- [ ] One folder per window S run: `~/Downloads/<session>/<run>/` holding that run's `IMG_xxxx.MOV` (e.g. `~/Downloads/2026-11-20/IS02_S/IMG_2415.MOV`)
- [ ] Pi runs to the Mac: `rsync -av nelson@pivcam.local:~/piv_runs/ ~/piv_runs/`
- [ ] Export each W run, same `--rotate` for every W folder: `python3 pivcam.py export ~/piv_runs/<run folder> --stride 1 --rotate 90` (10 fps and 20 fps runs are already at the PIV spacing, so stride 1; for runs recorded at 40 fps before 2026-11-15 use stride 4 at MS/IS. If the wall moves more than ≈ 12 px per pair at OS, record OS at 40 fps for ≈ 60 s instead)
- [ ] Back up the iPhone videos, `~/piv_runs` and the log workbook

## I. Masks (✋ manual, window S)

The pipeline builds the cone part of each mask itself; you draw only the **column mask**, and where its bottom edge sits sets the interface band. With the new camera position the old masks don't fit: draw new ones.

- [ ] Grab a frame from one run: `ffmpeg -ss 5 -i ~/Downloads/<session>/<run>/IMG_xxxx.MOV -frames:v 1 ~/Downloads/<session>/<run>/<run>_frame.png`
- [ ] On a copy (`<run>_marked.png`), paint pure red over:
  - everything outside the column's inner walls, and any glare stripe on a wall
  - **the lip band and everything below it**: the bottom edge of the red goes exactly along the **top** of the glass lip/tube end, where the column's clear view ends. Do **not** paint around the cone or the bed: the pipeline opens the cone interior down to the bed surface and masks the band
  - anything above the column you don't want analysed (clamps, cap)
- [ ] Convert (from the repo root): `.venv/bin/python src/experiment/piv_prep.py mask ~/Downloads/<session>/<run>/<run>_marked.png ~/Downloads/<session>/<run>/mask_<run>.png`
- [ ] If the phone didn't move during the session, the same mask fits every run: copy it into each run folder as `mask_<run>.png` (outputs are written next to the mask, so keep one per run folder). If it moved, draw one per run (or per position)
- [ ] Copy `params/piv_sessions/TEMPLATE.yaml` to `params/piv_sessions/<session>.yaml`; fill in each run's clip, mask, px/mm (section C), skip times (cut the startup and the stop: ≈ 1.5 s / 1 s), and the W runs' export folders, px/mm and `roi_xywh`

## J. Processing (from the repo root)

- [ ] Geometry and masks only first: `.venv/bin/python src/experiment/piv_session.py params/piv_sessions/<session>.yaml --steps background,measure,masks`
- [ ] ✋ **Check `experimental-results/<session>/spout_window_<run>.png` for every S run:**
  - blue axis follows the middle of the cone and column; yellow lines sit on the cone's outer edges
  - green points trace the line where the packed bed starts (still balls below, streaks above)
  - magenta mark(s) at the wall contact, at least one side; the printout says `wall contact L`, `R` or `L+R`, never `NONE`
  - white window from the bed surface up, wall to wall
  - if the axis is wrong: background beside the cone not dark enough (lighting, or raise `spout_window.dark`) or something else in the search (`cone_scan_half_width`). If no wall contact: glare on both walls; fix the lighting for the next session, or note the run
- [ ] ✋ **Check `mask_<run>_cone_check.png` next to each mask** (red masked, yellow interface band, clear analysed):
  - the yellow band must cover every glass line of the lip/tube end/flare, with no glass line showing in the clear area just below it. If one does: raise `cone_mask.band_min_mm`
  - with the level camera the lip is seen nearly edge-on: the band can be much thinner than on 2026-11-05 (4.6 mm). If the yellow band reaches well below the last glass line, lower `band_min_mm` (keep ≥ ≈ 1 mm of margin)
  - the clear cone area must stop short of the glass edges on both sides; if refraction streaks show inside it, raise `cone_mask.inset_mm`
  - the printout must not say `band does not separate column and cone`
  - ✋ log every setting you change in `params/piv_experiment.yaml` with a `source:` note (date, why)
- [ ] After any change: rerun `--steps measure,masks` and recheck
- [ ] Frames and config: `.venv/bin/python src/experiment/piv_session.py params/piv_sessions/<session>.yaml` (≈ 1–2 min and 1.5 GB per S run at 12 s; more for longer clips)
- [ ] MATLAB (PIVlab on the path; MATLAB needs Documents and Downloads access in System Settings → Privacy & Security → Files and Folders): paste the `run_piv_all(...)` call the pipeline prints
- [ ] ✋ Check `experimental-results/<session>/piv_summary.csv` and `<run>_window.png`: S window coverage ≈ 85–90 % (grey = interface band and masked cells only); spout centre low and annulus high in the mean maps; W runs' valid % sensible
- [ ] To redo runs after changing masks or settings: add `--archive` (moves their old results aside), then rerun the MATLAB call

## K. Before comparing with the simulation

- [ ] ✋ Bed surface: compare each run's measured surface (`spout_window.csv`) with the simulation's at the same flow; a mismatch points at charge or packing first
- [ ] ✋ The simulated maps must get the same NaN cells (interface band, masked walls) before scoring CC/SSI/MSE, and the same gap handling (`empty_windows` in `params/piv_c26.yaml`)
- [ ] ✋ Compare at matched U/U_ms if the simulation's Q_ms differs from the measured one
- [ ] ✋ The simulations so far use N₂ (24.7 / 27.8 / 31.6 LPM N₂). Rerun them with air properties (ρ ≈ 1.20 kg/m³ at 20 °C instead of 1.165; μ ≈ 1.81 × 10⁻⁵ instead of 1.76 × 10⁻⁵ Pa·s) at the air flows each condition actually reached

## Safety at all times

- Safety glasses; mesh cap always fitted
- Regulator ≤ 30 psig (the compressor tank is at much higher pressure); never block the line downstream of the rotameter
- Work over a tray; sweep up spilled balls immediately
