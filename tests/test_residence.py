"""Tests for src.post.residence.

Hand-calc checks pin the residence-time estimator to known trajectories.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.post.residence import (
    ResidenceResult,
    compute_residence_time,
    fountain_region_fn,
    plot_residence_histogram,
    spout_region_fn,
)


def test_residence_hand_calc_single_particle():
    """Hand calc: one particle at x=z=0 moving linearly from y=0 to
    y=0.1 m over t in [0, 1] s.  Spout = {|r| <= 0.002, 0 <= y <= 0.045}.
    The particle is inside the spout while y <= 0.045, i.e. t <= 0.45.
    With frames at dt_frame = 0.1 s (t = 0.0, 0.1, 0.2, ..., 1.0), the
    particle is inside at t = 0.0, 0.1, 0.2, 0.3, 0.4 => 5 frames.
    (Upper bound 0.045 is chosen above an integer step of y so floating-
    point accumulation in t does not straddle the boundary.)
    """
    frame_dt = 0.1
    times = [round(i * frame_dt, 6) for i in range(11)]  # 11 frames
    frames = []
    pid = np.array([7], dtype=np.int64)
    for t in times:
        y = 0.1 * t                                 # linear ramp
        pos = np.array([[0.0, y, 0.0]])
        frames.append((float(t), pos, pid))

    spout_fn = spout_region_fn(R_i_m=0.002, cone_top_y_m=0.045,
                               H_static_m=0.045)
    res = compute_residence_time(frames, spout_fn, region_name="spout")
    assert isinstance(res, ResidenceResult)
    # 5 of 11 frames inside -> hits=5; residence = 5 * (1.0 / 10) = 0.5 s.
    assert res.hits_frames.tolist() == [5]
    assert res.residence_s[0] == pytest.approx(0.5, abs=1e-9)
    assert res.frame_dt_s == pytest.approx(0.1, rel=1e-6)
    assert res.particle_ids.tolist() == [7]


def test_residence_spread_across_particles():
    """Three particles with known residence patterns:
      - id 1 is always inside (10 frames)
      - id 2 is inside for 3 frames
      - id 3 never enters the region (should not appear in results)
    """
    frame_dt = 0.5
    times = np.arange(0.0, 5.0 - 1e-9, frame_dt)  # 10 frames
    frames = []
    for i, t in enumerate(times):
        # id 1 at origin (always in region)
        # id 2 at origin only for first 3 frames, then far away
        # id 3 always far away
        y2 = 0.0 if i < 3 else 10.0
        pos = np.array([
            [0.0, 0.0, 0.0],   # id 1
            [0.0, y2,  0.0],   # id 2
            [0.0, 10.0, 0.0],  # id 3
        ])
        ids = np.array([1, 2, 3], dtype=np.int64)
        frames.append((float(t), pos, ids))

    # Region = {|y| < 1 m}
    def region_fn(pos):
        return np.abs(pos[:, 1]) < 1.0

    res = compute_residence_time(frames, region_fn, region_name="box")
    # Only ids 1 and 2 appear (id 3 never entered).
    assert res.particle_ids.tolist() == [1, 2]
    # id 1: 10 frames in region -> 10 * dt where dt computed from 10 frames
    # over 4.5 s window is dt_eff = 4.5 / 9 = 0.5.  So residence = 10 * 0.5
    # = 5.0 s.
    # id 2: 3 frames -> 1.5 s.
    assert res.hits_frames.tolist() == [10, 3]
    assert res.residence_s[0] == pytest.approx(5.0, rel=1e-6)
    assert res.residence_s[1] == pytest.approx(1.5, rel=1e-6)
    summary = res.summary()
    assert summary["n_particles"] == 2
    assert summary["residence_max_s"] == pytest.approx(5.0, rel=1e-6)
    assert summary["residence_min_s"] == pytest.approx(1.5, rel=1e-6)


def test_residence_skips_startup_window():
    """Frames before t_start_s must be ignored."""
    frames = []
    pid = np.array([0], dtype=np.int64)
    for t in np.linspace(0.0, 2.0, 21):
        pos = np.array([[0.0, 0.0, 0.0]])  # always in region
        frames.append((float(t), pos, pid))

    def region_fn(pos):
        return np.ones(pos.shape[0], dtype=bool)

    # Skip the first 1 s of the trajectory.
    res = compute_residence_time(
        frames, region_fn, region_name="all",
        t_start_s=1.0,
    )
    assert res.t_window_s[0] == pytest.approx(1.0, abs=1e-9)
    assert res.t_window_s[1] == pytest.approx(2.0, abs=1e-9)
    # 11 frames kept in [1.0, 2.0] with dt = 0.1 -> 11 hits -> residence
    # = 11 * (1.0 / 10) = 1.1 s.
    assert res.hits_frames.tolist() == [11]
    assert res.residence_s[0] == pytest.approx(1.1, rel=1e-6)


def test_spout_region_fn_bounds():
    """Hand check: Case V spout = {|r| <= 2 mm, 0 <= y <= 32.2 mm}."""
    spout_fn = spout_region_fn(R_i_m=0.002, cone_top_y_m=0.040,
                               H_static_m=0.0322)
    pts = np.array([
        [0.000, 0.016, 0.000],   # on axis, inside bed -> IN
        [0.0015, 0.016, 0.0],    # r = 1.5 mm, inside -> IN
        [0.003, 0.016, 0.0],     # r = 3 mm > R_i -> OUT
        [0.000, 0.050, 0.000],   # above H_static -> OUT
        [0.000, -0.005, 0.000],  # below orifice -> OUT
    ])
    mask = spout_fn(pts)
    assert mask.tolist() == [True, True, False, False, False]


def test_fountain_region_fn_bounds():
    """Fountain = {|r| <= R_c, H_static < y <= H_dom}."""
    f_fn = fountain_region_fn(R_c_m=0.025, H_static_m=0.0322, H_dom_m=0.20)
    pts = np.array([
        [0.000, 0.015, 0.000],   # below H_static -> OUT
        [0.000, 0.050, 0.000],   # above bed on axis -> IN
        [0.020, 0.050, 0.000],   # radial 20 mm < R_c -> IN
        [0.030, 0.050, 0.000],   # radial 30 mm > R_c -> OUT
        [0.000, 0.250, 0.000],   # above H_dom -> OUT
    ])
    mask = f_fn(pts)
    assert mask.tolist() == [False, True, True, False, False]


def test_residence_result_summary_empty():
    """A region nobody enters produces an empty but well-formed result."""
    frames = []
    pid = np.array([0], dtype=np.int64)
    for t in np.linspace(0.0, 1.0, 11):
        frames.append((float(t), np.array([[10.0, 10.0, 10.0]]), pid))

    def never_in(pos):
        return np.zeros(pos.shape[0], dtype=bool)

    res = compute_residence_time(frames, never_in, region_name="empty")
    assert res.particle_ids.size == 0
    assert res.residence_s.size == 0
    s = res.summary()
    assert s["n_particles"] == 0
    assert s["residence_mean_s"] == 0.0


def test_plot_residence_histogram_writes_file(tmp_path):
    """plot_residence_histogram should produce a PNG without errors."""
    frames = []
    pids = np.array([1, 2, 3, 4, 5], dtype=np.int64)
    rng = np.random.default_rng(0)
    for t in np.linspace(0.0, 1.0, 11):
        pos = rng.uniform(-0.01, 0.01, size=(5, 3))
        frames.append((float(t), pos, pids))

    def region_fn(pos):
        return np.linalg.norm(pos, axis=1) < 0.5  # all inside

    res = compute_residence_time(frames, region_fn, region_name="spout")
    out = tmp_path / "hist.png"
    plot_residence_histogram({"spout": res}, out)
    assert out.exists() and out.stat().st_size > 0
