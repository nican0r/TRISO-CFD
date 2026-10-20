"""Unit tests for the Day-13 D_sweep13 enumeration.

Verifies that the OFAT sweep expansion:
  - produces exactly 12 cases (baseline + 11 variants);
  - puts the baseline at index 0 with Day-10 settings;
  - puts every non-baseline case on exactly one axis (OFAT invariant);
  - lands on 2+ runs for every axis declared in params/sweep_V_3d.yaml
    (counting the baseline as a point on each axis).

The dry-run path through ``materialize_sweep`` also exercises the gas
property and particle-density lookups without writing anything to disk.
"""
from __future__ import annotations

from pathlib import Path

from src.run_V_3d_day13 import (
    SweepCase,
    _enumerate_sweep,
    materialize_sweep,
)


REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = REPO_ROOT / "cases" / "V_3d" / "template.mfx.j2"


def test_sweep_has_12_cases() -> None:
    cases = _enumerate_sweep()
    assert len(cases) == 12, f"expected 12 cases, got {len(cases)}"


def test_sweep_baseline_matches_day10() -> None:
    cases = _enumerate_sweep()
    base = cases[0]
    assert base.axis == "baseline"
    assert base.U_in_m_s == 30.0
    assert base.gas_case == "air_25C"
    assert base.rho_p_kg_m3 == 6050.0
    assert base.drag_type == "SYAM_OBRIEN"
    assert base.mppic_coeff_en1 == 0.85


def _differs_from_baseline(c: SweepCase, b: SweepCase) -> set[str]:
    diffs: set[str] = set()
    if abs(c.U_in_m_s - b.U_in_m_s) > 1e-6:
        diffs.add("flow")
    if c.gas_case != b.gas_case:
        diffs.add("gas")
    if abs(c.rho_p_kg_m3 - b.rho_p_kg_m3) > 1e-6:
        diffs.add("density")
    if c.drag_type != b.drag_type:
        diffs.add("drag")
    if abs(c.mppic_coeff_en1 - b.mppic_coeff_en1) > 1e-6:
        diffs.add("restitution")
    return diffs


def test_sweep_is_ofat() -> None:
    """Each non-baseline case perturbs exactly one axis vs the baseline."""
    cases = _enumerate_sweep()
    base = cases[0]
    for c in cases[1:]:
        diffs = _differs_from_baseline(c, base)
        assert len(diffs) == 1, (
            f"case axis={c.axis} value={c.label} perturbs {diffs}, "
            f"expected a single-axis change"
        )
        assert c.axis in diffs, (
            f"case axis label {c.axis} does not match detected diff {diffs}"
        )


def test_sweep_axes_populated() -> None:
    """Every axis declared in params/sweep_V_3d.yaml appears at least once."""
    cases = _enumerate_sweep()
    axes_hit = {c.axis for c in cases}
    expected = {"baseline", "flow", "gas", "density", "drag", "restitution"}
    assert axes_hit == expected, f"missing axes: {expected - axes_hit}"


def test_sweep_dry_run_builds_manifests(tmp_path: Path) -> None:
    """materialize_sweep dry-run returns a per-case manifest list."""
    manifests = materialize_sweep(
        template=TEMPLATE,
        sweep_dir=tmp_path,
        tstop_s=5.5,
        dry_run=True,
        stl_source=None,
    )
    assert len(manifests) == 12
    base = manifests[0]
    assert base["axis"] == "baseline"
    assert base["U_in_m_s"] == 30.0
    # Day-10 R4 straight-stub refinement: R_stub = R_i so bc_v_g_mi equals
    # U_in_m_s directly (no mass-flux scaling).  See notes/day10_summary.md R4.
    assert abs(base["bc_v_g_mi_m_s"] - 30.0) < 1e-6
    # Nothing should have been written in dry-run mode.
    assert not any(tmp_path.iterdir())


def test_sweep_density_case_uses_uo2() -> None:
    cases = _enumerate_sweep()
    density_cases = [c for c in cases if c.axis == "density"]
    assert len(density_cases) == 1
    assert density_cases[0].rho_p_kg_m3 == 10800.0


def test_sweep_gas_cases_present() -> None:
    cases = _enumerate_sweep()
    gas_cases = {c.gas_case for c in cases if c.axis == "gas"}
    assert gas_cases == {"ar_20C", "ar_1300C", "ar_h2_1300C"}


def test_sweep_restitution_cases_bracket_baseline() -> None:
    cases = _enumerate_sweep()
    rest_vals = sorted(c.mppic_coeff_en1 for c in cases if c.axis == "restitution")
    assert rest_vals == [0.80, 0.90]


def test_sweep_flow_axis_hits_each_ratio() -> None:
    cases = _enumerate_sweep()
    flow_ratios = sorted(c.U_over_U_ms for c in cases if c.axis == "flow")
    # Baseline covers 1.9, so flow axis adds {1.1, 1.3, 1.5, 1.7}.
    assert flow_ratios == [1.1, 1.3, 1.5, 1.7]
    # U_in should scale linearly with the ratio: U_in = r * 15.92 m/s.
    per_unit = 0.1019 * 12.5 * 12.5
    for c in cases:
        if c.axis == "flow":
            expected = c.U_over_U_ms * per_unit
            assert abs(c.U_in_m_s - expected) < 1e-6, (
                f"flow case r={c.U_over_U_ms} U_in={c.U_in_m_s} "
                f"expected {expected}"
            )
