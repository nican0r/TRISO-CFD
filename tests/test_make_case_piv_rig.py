"""Tests for the PIV rig model: the C26 layout with the measured values of
data/piv_rig (params *_piv_rig blocks, rim pocket STL, --rig piv_rig)."""

from __future__ import annotations

import csv
import json
import math
import re
import sys

import numpy as np
import pytest

from src.correlations import rotameter_standard_flow
from src.make_case import REPO_ROOT, _load_yaml, render_case
from src.make_case_c26 import _volume_below, build_C26_3d_params, default_gridmap, load_sweep
from src.make_stl_c26_fullface import build_cone_column_stl_fullface, inside_fullface_solid
from tests.test_make_case_c26 import C26_NEW_KEYWORDS, V3D_DEM_TEMPLATE, _keywords
from tests.test_make_stl_c26_apex import _read

TEMPLATE = REPO_ROOT / "cases" / "C26_3d" / "template_dem.mfx.j2"
APPARATUS = REPO_ROOT / "data" / "piv_rig" / "spouted-bed-piv-experiment-log-apparatus.csv"
PARTICLES = REPO_ROOT / "data" / "piv_rig" / "spouted-bed-piv-experiment-log-particles.csv"

# Ideal-gas N2 at 25 C, 1 atm: rho = p M / (R T).
RHO_N2_25C = 101325.0 * 28.0134e-3 / (8.314462618 * 298.15)    # = 1.1451 kg/m^3
TAN30 = math.tan(math.radians(30.0))


def _case(case_id: str) -> dict:
    return next(c for c in load_sweep("piv_rig")["cases"] if c["id"] == case_id)


def _build(case_id: str = "r01", **kw) -> dict:
    return build_C26_3d_params(_case(case_id), rig="piv_rig", **kw)


@pytest.fixture(scope="module")
def r01() -> dict:
    return _build()


@pytest.fixture(scope="module")
def apparatus() -> dict:
    """Apparatus sheet: measurement ID -> value used [mm]."""
    with APPARATUS.open(newline="") as f:
        rows = list(csv.reader(f))
    return {r[0]: float(r[6]) for r in rows if re.fullmatch(r"[FTN]\d+", r[0])}


@pytest.fixture(scope="module")
def particles_sheet() -> dict:
    """Particles sheet: first column -> second column, and the raw samples."""
    with PARTICLES.open(newline="") as f:
        rows = list(csv.reader(f))
    return {
        "derived": {r[0]: r[1] for r in rows if r[0] and len(r) > 1},
        "samples": [(float(r[1]), int(r[2])) for r in rows if r[0].startswith("Sample ")],
        "balls": [float(r[5]) for r in rows if r[4].startswith("Ball ")],
    }


# ---------------- params against the measurement sheets ----------------

def test_geometry_yaml_matches_apparatus_sheet(apparatus):
    bed = _load_yaml(REPO_ROOT / "params" / "geometry.yaml")["bed_piv_rig"]
    assert bed["D_c_m"] * 1e3 == pytest.approx(apparatus["T1"])
    assert bed["D_nozzle_m"] * 1e3 == pytest.approx(apparatus["N1"])
    assert bed["D_throat_m"] * 1e3 == pytest.approx(apparatus["N1"])
    assert bed["D_recess_top_m"] * 1e3 == pytest.approx(apparatus["N2"])
    assert bed["D_glass_bore_m"] * 1e3 == pytest.approx(apparatus["F1"])
    assert bed["L_straight_bore_m"] * 1e3 == pytest.approx(apparatus["F12"])
    assert apparatus["F12"] == pytest.approx(3.60)            # remeasured 2026-11-03
    assert bed["D_rim_m"] * 1e3 == pytest.approx(apparatus["F8"])
    assert bed["y_rim_top_m"] * 1e3 == pytest.approx(apparatus["F11"])
    assert bed["L_tube_m"] * 1e3 == pytest.approx(apparatus["T3"])
    assert bed["cone_angle_deg"] == 60        # user decision: 60 deg exact


def test_particles_yaml_matches_particles_sheet(particles_sheet):
    feed = _load_yaml(REPO_ROOT / "params" / "particles.yaml")["case_piv_rig_ss"]
    derived = particles_sheet["derived"]
    assert feed["rho_p_kg_per_m3"] == pytest.approx(float(derived["Density used"]))
    assert feed["d_p_mean_m"] * 1e3 == pytest.approx(float(derived["Diameter used"]))
    # the sheet's derived numbers follow from its raw samples
    d = np.array(particles_sheet["balls"])
    assert d.mean() == pytest.approx(0.822, abs=1e-6)
    assert math.sqrt(feed["d_p_var_m2"]) * 1e6 == pytest.approx(d.std(ddof=1) * 1e3, abs=0.05)
    m_g, n = map(sum, zip(*particles_sheet["samples"]))
    mg_per_ball = 1e3 * m_g / n
    assert mg_per_ball == pytest.approx(2.2059, abs=1e-4)
    # 27,200 balls in the charge make the 60 g
    n_charge = float(derived["Balls in charge, N"].replace(",", ""))
    assert n_charge * mg_per_ball * 1e-3 == pytest.approx(feed["inventory_g"], rel=1e-3)


def test_sweep_flows_and_weight():
    sweep = load_sweep("piv_rig")
    assert [(c["id"], c["flow_slpm"]) for c in sweep["cases"]] == [
        ("r01", 24), ("r02", 26.5), ("r03", 30),
        ("q1", 25.40), ("q2", 28.19), ("q3", 32.16),
        ("a1", 24.98), ("a2", 27.72), ("a3", 31.63),
        ("s1", 24.98), ("s2", 27.72), ("s3", 31.63),
        ("f1", 24.98), ("f2", 27.72), ("f3", 31.63),
        ("e1", 24.98), ("e2", 27.72), ("e3", 31.63),
        ("w2", 27.72),
        ("fw1", 24.98), ("fw2", 27.72), ("fw3", 31.63)]
    assert {c["inventory_g"] for c in sweep["cases"]} == {60}
    assert sweep["base"]["stat_wt"] == 1
    assert sweep["base"]["gas_case"] == "n2_25C"


def test_q_flows_are_the_converted_rotameter_readings():
    """q1-q3 are the air-scale readings 24 / 26.5 / 30 as N2 at the rig's slpm
    reference.  Hand values for a reading of 24: p_back = 0.0085 * 24^2 + 0.5 =
    5.396 kPa; 24 * 1.01699 * sqrt(106.721 / 101.325) * sqrt(293.15 / 294.817)
    = 24.98 LPM N2 at 20 C; * 298.15 / 293.15 = 25.40 slpm."""
    sweep = load_sweep("piv_rig")
    rot = sweep["rotameter"]
    T_ref = _load_yaml(REPO_ROOT / "params" / "gases.yaml")["slpm_reference_piv_rig"]["T_K"]
    readings = {c["id"]: c["rotameter_lpm"] for c in sweep["cases"]
                if "rotameter_lpm" in c and "gas_case" not in c}
    assert readings == {"q1": 24, "q2": 26.5, "q3": 30}
    assert max(readings.values()) <= rot["full_scale_lpm"]
    for cid, reading in readings.items():
        p_back = 1e3 * (rot["back_pressure_kPa_per_lpm2"] * reading ** 2 + rot["bed_back_pressure_kPa"])
        q_cal = rotameter_standard_flow(reading, rot["M_cal_kg_mol"], rot["M_gas_kg_mol"],
                                        rot["p_cal_Pa"] + p_back, rot["p_cal_Pa"],
                                        rot["T_gas_K"], rot["T_cal_K"])
        assert _case(cid)["flow_slpm"] == pytest.approx(q_cal * T_ref / rot["T_cal_K"], abs=0.005)
    assert _case("q1")["flow_slpm"] == pytest.approx(25.40, abs=0.005)


def test_air_flows_drop_only_the_gas_factor_of_the_conversion():
    """a1-a3 are the readings of q1-q3 with air on the air scale, so the molar
    mass factor is 1.  Hand values for a reading of 24: 24 * sqrt(106.721 /
    101.325) * sqrt(293.15 / 294.817) = 24.56 LPM air at 20 C; * 298.15 / 293.15
    = 24.98 slpm, which is q1 / sqrt(28.97 / 28.01)."""
    sweep = load_sweep("piv_rig")
    rot = sweep["rotameter"]
    T_ref = _load_yaml(REPO_ROOT / "params" / "gases.yaml")["slpm_reference_piv_rig_air"]["T_K"]
    pairs = {"a1": "q1", "a2": "q2", "a3": "q3"}
    for air, n2 in pairs.items():
        reading = _case(air)["rotameter_lpm"]
        assert reading == _case(n2)["rotameter_lpm"]
        p_back = 1e3 * (rot["back_pressure_kPa_per_lpm2"] * reading ** 2 + rot["bed_back_pressure_kPa"])
        q_cal = rotameter_standard_flow(reading, rot["M_cal_kg_mol"], rot["M_cal_kg_mol"],
                                        rot["p_cal_Pa"] + p_back, rot["p_cal_Pa"],
                                        rot["T_gas_K"], rot["T_cal_K"])
        assert _case(air)["flow_slpm"] == pytest.approx(q_cal * T_ref / rot["T_cal_K"], abs=0.005)
        gas_factor = math.sqrt(rot["M_cal_kg_mol"] / rot["M_gas_kg_mol"])
        assert _case(n2)["flow_slpm"] / _case(air)["flow_slpm"] == pytest.approx(gas_factor, abs=5e-4)
    assert _case("a1")["flow_slpm"] == pytest.approx(24.98, abs=0.005)


# ---------------- hand values ----------------

def test_gas_is_nitrogen_at_25c(r01):
    assert r01["gas_short"] == "N2"
    assert r01["rho_g_kg_m3"] == pytest.approx(RHO_N2_25C, rel=2e-3)
    assert r01["rho_ref_kg_m3"] == pytest.approx(RHO_N2_25C, rel=2e-3)
    # N2 at 298 K: 1.78e-5 Pa s (Poling et al. tables) within 2 %
    assert r01["mu_g_pa_s"] == pytest.approx(1.78e-5, rel=0.02)


def test_air_cases_use_air_for_the_gas_and_the_flow_reference():
    # Ideal gas, 0.79 N2 + 0.21 O2 (M = 28.850 g/mol), 25 C, 1 atm: 1.1792 kg/m^3.
    rho = 101325.0 * 28.850e-3 / (8.314462618 * 298.15)
    p = _build("a1")
    assert (p["gas_short"], p["gas_case"]) == ("air", "air_25C")
    assert p["rho_g_kg_m3"] == pytest.approx(rho, rel=2e-3)
    assert p["rho_ref_kg_m3"] == pytest.approx(rho, rel=2e-3)
    # Air at 298 K: 1.84e-5 Pa s (Incropera tables) within 2 %
    assert p["mu_g_pa_s"] == pytest.approx(1.84e-5, rel=0.02)
    # m_dot = 24.98 / 60000 m^3/s * 1.1792 kg/m^3
    assert p["ps_massflow_g_kg_s"] == pytest.approx(4.909e-4, rel=2e-3)
    assert "air" in p["description"]


def test_n2_rows_keep_the_nitrogen_gas():
    p = _build("q1")
    assert (p["gas_short"], p["gas_case"]) == ("N2", "n2_25C")


CONTACT_KEYS = ("kn", "kn_w", "kt_fac", "kt_w_fac", "des_etat_fac", "des_etat_w_fac",
                "drag_type", "des_interp_scheme", "des_epg_clip")


@pytest.mark.parametrize("s_id,a_id", [("s1", "a1"), ("s2", "a2"), ("s3", "a3")])
def test_steel_contact_rows_change_only_restitution_and_friction(s_id, a_id):
    s, a = _build(s_id), _build(a_id)
    assert s["dem_case"] == "spouted_bed_piv_rig_3d_dem_steel"
    assert a["dem_case"] == "spouted_bed_piv_rig_3d_dem"
    assert (s["des_en_input_pp"], s["des_en_input_pw"], s["mew"], s["mew_w"]) == (0.9, 0.9, 0.3, 0.3)
    assert (a["des_en_input_pp"], a["des_en_input_pw"], a["mew"], a["mew_w"]) == (0.5, 0.5, 0.1, 0.1)
    for k in CONTACT_KEYS:
        assert s[k] == a[k], k
    # same air, flow, charge and jet: the contact change is the only difference
    for k in ("gas_case", "flow_slpm", "ps_massflow_g_kg_s", "ps_v_g_m_s", "inventory_kg",
              "cgp_stat_wt", "dt_rayleigh_s", "H_ic_m"):
        assert s[k] == a[k], k


@pytest.mark.parametrize("cid,a_id,block,want", [
    (f"{k}{n}", f"a{n}", f"spouted_bed_piv_rig_3d_dem_{block}", want)
    for k, block, want in (("f", "friction", (0.5, 0.5, 0.3, 0.3)), ("e", "restitution", (0.9, 0.9, 0.1, 0.1)))
    for n in (1, 2, 3)])
def test_one_at_a_time_contact_rows(cid, a_id, block, want):
    p, a = _build(cid), _build(a_id)
    assert p["dem_case"] == block
    assert (p["des_en_input_pp"], p["des_en_input_pw"], p["mew"], p["mew_w"]) == want
    for k in CONTACT_KEYS + ("gas_case", "flow_slpm", "ps_massflow_g_kg_s", "ps_v_g_m_s", "inventory_kg",
                             "cgp_stat_wt", "H_ic_m"):
        assert p[k] == a[k], k


def test_wet_wall_row_adds_wall_adhesion_only(tmp_path):
    p, a = _build("w2"), _build("a2")
    assert p["dem_case"] == "spouted_bed_piv_rig_3d_dem_wetwall"
    assert a["wall_adhesion"] is None
    for k in CONTACT_KEYS + ("mew", "des_en_input_pp", "des_en_input_pw", "gas_case", "flow_slpm",
                             "ps_massflow_g_kg_s", "ps_v_g_m_s", "inventory_kg", "cgp_stat_wt",
                             "dt_rayleigh_s", "H_ic_m"):
        assert p[k] == a[k], k
    assert p["mew_w"] == 0.4
    # hand-worked: ball 7585 kg/m^3 x pi/6 x (822 um)^3 = 2.2058e-6 kg, weight
    # 2.1632e-5 N; 5 weights = 1.0816e-4 N; A_w = 6 F s_in^2 / R with s_in =
    # 20 um, R = 411 um -> 6.316e-10 J
    w = p["wall_adhesion"]
    assert w["force_N"] == pytest.approx(1.0816e-4, rel=2e-3)
    assert w["wall_hamaker_J"] == pytest.approx(6.316e-10, rel=2e-3)
    # MFiX's plateau force A_w R / (6 s_in^2) returns the wanted pull
    assert w["wall_hamaker_J"] * 0.5 * p["d_p_m"] / (6 * w["inner_cutoff_m"] ** 2) == pytest.approx(w["force_N"])
    wet, dry = tmp_path / "w2.mfx", tmp_path / "a2.mfx"
    render_case(TEMPLATE, p, wet)
    render_case(TEMPLATE, a, dry)
    text = wet.read_text()
    for line in ("use_cohesion          = .True.", "van_der_waals         = .True.",
                 "hamaker_constant      = 0.0", "wall_vdw_inner_cutoff = 2e-05",
                 "wall_vdw_outer_cutoff = 4e-05"):
        assert line in text, line
    assert "cohesion" not in dry.read_text()


@pytest.mark.parametrize("n", (1, 2, 3))
def test_friction_wet_wall_rows(n, tmp_path):
    p, f, w = _build(f"fw{n}"), _build(f"f{n}"), _build("w2")
    assert p["dem_case"] == "spouted_bed_piv_rig_3d_dem_friction_wetwall"
    # the friction row plus w2's wall pull plus wall rolling friction
    for k in CONTACT_KEYS + ("mew", "mew_w", "des_en_input_pp", "des_en_input_pw", "gas_case", "flow_slpm",
                             "ps_massflow_g_kg_s", "ps_v_g_m_s", "inventory_kg", "cgp_stat_wt",
                             "dt_rayleigh_s", "H_ic_m"):
        assert p[k] == f[k], k
    assert p["wall_adhesion"] == w["wall_adhesion"]
    assert (p["mew_rw"], f["mew_rw"], w["mew_rw"]) == (0.1, None, None)
    # hand-worked: a lone ball on the 60-deg cone wall rolls under m g R sin60 and
    # is held by mew_rw x 2R x (5 + cos60) m g, so it holds above 0.866 / 11 = 0.0787
    assert p["mew_rw"] > math.sin(math.radians(60)) / (2 * (5 + math.cos(math.radians(60))))
    wet, dry = tmp_path / "fw.mfx", tmp_path / "f.mfx"
    render_case(TEMPLATE, p, wet)
    render_case(TEMPLATE, f, dry)
    assert "  mew_rw               = 0.1\n" in wet.read_text()
    assert "use_cohesion          = .True." in wet.read_text()
    assert "mew_rw" not in dry.read_text()


def test_default_rows_keep_the_c26_contact_block():
    for cid in ("r01", "q2", "a3"):
        p = _build(cid)
        assert p["dem_case"] == "spouted_bed_piv_rig_3d_dem"
        assert (p["des_en_input_pp"], p["mew_w"]) == (0.5, 0.1)


def test_unknown_dem_case_rejected():
    case = dict(_case("a1"), dem_case="no_such_block")
    with pytest.raises(KeyError, match="dem_case"):
        build_C26_3d_params(case, rig="piv_rig")


def test_steel_contact_deck_carries_the_values(tmp_path):
    out = tmp_path / "s1"
    out.mkdir()
    render_case(TEMPLATE, _build("s1"), out / "RIG_s1.mfx")
    text = (out / "RIG_s1.mfx").read_text()

    def value(name: str) -> str:
        return re.search(rf"^\s*{re.escape(name)}\s*=\s*(\S+)", text, re.M).group(1)

    assert value("des_en_input(1)") == "0.9"
    assert value("des_en_wall_input(1)") == "0.9"
    assert value("mew") == "0.3"
    assert value("mew_w") == "0.3"
    assert value("kn") == "1000.0"
    assert "spouted_bed_piv_rig_3d_dem_steel" in text


@pytest.mark.parametrize("cid,slpm,u_nozzle,u_face", [
    # Q = slpm / 60000; orifice pi/4 (2.7 mm)^2 = 5.7256 mm^2; dx^2 = 5.8980 mm^2
    ("r01", 24.0, 69.86, 67.82),
    ("r02", 26.5, 77.14, 74.88),
    ("r03", 30.0, 87.33, 84.78),
    ("q1", 25.40, 73.94, 71.78),
    ("q2", 28.19, 82.06, 79.66),
    ("q3", 32.16, 93.61, 90.88),
    ("a1", 24.98, 72.71, 70.59),
    ("a2", 27.72, 80.69, 78.33),
    ("a3", 31.63, 92.07, 89.38),
])
def test_jet_velocities_hand_values(cid, slpm, u_nozzle, u_face):
    p = _build(cid)
    assert p["U_nozzle_m_s"] == pytest.approx(u_nozzle, abs=0.02)
    assert p["ps_v_g_m_s"] == pytest.approx(u_face, abs=0.02)
    assert p["ps_massflow_g_kg_s"] == pytest.approx(slpm / 60000.0 * p["rho_ref_kg_m3"], rel=1e-9)
    # the paper's step stays below recipe Rule 9 at every flow
    assert p["dt_max_s"] == pytest.approx(1.0e-5)


def test_mesh_hand_values(r01, apparatus):
    dx = 51.0e-3 / 21
    assert r01["dx_m"] == pytest.approx(dx)
    assert (r01["imax"], r01["jmax"], r01["kmax"]) == (23, 150, 23)
    assert r01["x_max_m"] == pytest.approx(11.5 * dx)
    assert r01["x_max_m"] > r01["R_rim_m"]                      # the rim fits the box
    # the source face is the orifice to within 3 %, as C26's is to within 1 %
    assert r01["ps_open_area_m2"] / (math.pi / 4 * 2.7e-3 ** 2) == pytest.approx(1.030, abs=1e-3)
    assert 2.0 < r01["dx_m"] / r01["d_p_m"] < 3.0               # C26 2.2.1 rule
    # the outlet is the whole-row height closest to the tube top
    tube_top = (apparatus["F11"] + apparatus["T3"]) * 1e-3
    assert abs(r01["H_dom_m"] - tube_top) < 0.5 * dx
    assert r01["H_dom_m"] == pytest.approx(146 * dx)


def test_wall_heights_hand_values(r01, apparatus):
    assert r01["R_c_m"] == pytest.approx(25.5e-3)
    assert r01["R_t_m"] == pytest.approx(1.35e-3)
    assert r01["R_glass_m"] == pytest.approx(8.155e-3)
    assert r01["cone_half_angle_deg"] == 30.0
    # recess line reaches the glass radius: (8.155 - 1.35) / tan 30
    assert r01["y_glass_join_m"] == pytest.approx(11.787e-3, abs=1e-6)
    # plug top (15.0 - 2.7) / 2 / tan 30 = 10.652, + F12 3.60
    assert r01["y_glass_cone_m"] == pytest.approx(14.252e-3, abs=1e-6)
    # + (27.5 - 8.155) / tan 30 = 33.507
    assert r01["h_cone_m"] == pytest.approx(47.759e-3, abs=1e-6)
    assert r01["y_rim_top_m"] == 0.050


def test_rim_height_stack_closes(r01, apparatus):
    # cone top + lip against the measured rim height, the sheet's +/- 1 mm check
    stack = r01["h_cone_m"] * 1e3 + apparatus["F10"]
    assert stack == pytest.approx(apparatus["F11"], abs=0.05)


def test_volume_below_hand_values():
    # Recess frustum 979.3 mm^3 (r 1.35 to 8.155), bore pi 8.155^2 x 2.4655 =
    # 515.1 mm^3, then the glass cone to r = 8.155 + 10 tan 30 at y_cone + 10 mm.
    R_t, R_g, y_c = 1.35e-3, 8.155e-3, 14.2521e-3
    v = lambda y: _volume_below(y, R_t, TAN30, R_g, y_c) * 1e9
    assert v((R_g - R_t) / TAN30) == pytest.approx(979.3, abs=0.2)
    assert v(y_c) == pytest.approx(979.3 + 515.1, abs=0.3)
    r1 = 8.155 + 10.0 * TAN30
    expected = 979.3 + 515.1 + math.pi / (3.0 * TAN30) * (r1 ** 3 - 8.155 ** 3)
    assert v(y_c + 10.0e-3) == pytest.approx(expected, abs=0.5)
    # no glass bore: a plain frustum
    h = 20.0e-3
    r = R_t + h * TAN30
    assert _volume_below(h, R_t, TAN30) == pytest.approx(
        math.pi * h / 3.0 * (R_t ** 2 + R_t * r + r ** 2), rel=1e-12)


def test_bed_stays_in_the_cone(r01):
    # 60 g / (7585 * 0.60) = 13,184 mm^3 (Particles sheet volume) in the measured
    # wall.  The sheet's 31.4 mm uses one cone from the orifice, which is 1.42 mm
    # too wide; this wall gives 33.2 mm.
    assert r01["H_static_m"] == pytest.approx(33.24e-3, abs=0.02e-3)
    assert r01["H_static_m"] < r01["H_ic_m"] < r01["h_cone_m"]


def test_ic_region_keeps_the_charge_on_a_grid_row(r01):
    # MFiX snaps ic_y_n to the nearest row and seeds ic_ep_s * V / V_p parcels.
    # Hand values: 0.30 needs 26,368 mm^3 = 42.12 mm = 17.34 rows -> 17 rows =
    # 41.286 mm; V(41.286) = 1,494.4 + 23,354 = 24,848 mm^3 ->
    # ic_ep_s = (60 g / 7585 kg/m^3) / V = 0.3183.
    assert r01["H_ic_m"] / r01["dx_m"] == pytest.approx(17.0)
    assert r01["H_ic_m"] == pytest.approx(41.286e-3, abs=1e-6)
    assert r01["eps_s_ic"] == pytest.approx(0.3183, abs=1e-4)
    assert r01["ep_g_ic"] == pytest.approx(1.0 - r01["eps_s_ic"])


def test_single_cell_inlet_is_the_default(r01):
    assert r01["stl_builder"] == "parametric_fullface"
    assert r01["axis_on_cell_face"] is False
    assert r01["ps_footprint_cells"] == 1 and r01["ps_momentum"] is True
    dx = r01["dx_m"]
    assert (r01["ps_cell_x_w_m"], r01["ps_cell_x_e_m"]) == pytest.approx((-dx / 2, dx / 2))
    assert (r01["ps_cell_y_s_m"], r01["ps_cell_y_n_m"]) == pytest.approx((-dx, 0.0), abs=1e-15)
    assert r01["ps_open_area_m2"] == pytest.approx(dx ** 2)
    assert r01["nozzle_neighbour_fluid_fraction"] < 0.01         # MFiX blocks them


def test_parcels_at_weight_one(r01):
    assert r01["cgp_stat_wt"] == 1.0
    assert r01["d_parcel_m"] == pytest.approx(822.0e-6)
    # 60 g / (7585 * pi/6 * E[d^3]) = the sheet's 27,200 balls
    assert r01["n_parcels_est"] == pytest.approx(27200, rel=1e-3)
    # the same parcel mass as a C26 YSZ W = 10 parcel, so the same contact time
    c26 = build_C26_3d_params(next(c for c in load_sweep()["cases"] if c["id"] == "c01"))
    assert r01["dt_rayleigh_s"] == pytest.approx(c26["dt_rayleigh_s"], rel=0.01)


def test_weight_floor_is_per_rig():
    assert build_C26_3d_params({**_case("r01"), "stat_wt": 1}, rig="piv_rig")["cgp_stat_wt"] == 1.0
    c01 = next(c for c in load_sweep()["cases"] if c["id"] == "c01")
    with pytest.raises(ValueError, match="stat_wt must be >= 10"):
        build_C26_3d_params({**c01, "stat_wt": 1})


def test_default_gridmap_for_the_rig_box():
    assert default_gridmap(rig="piv_rig") == ([11, 12], [], [11, 12])


def test_unknown_rig_rejected():
    with pytest.raises(ValueError, match="rig must be one of"):
        build_C26_3d_params(_case("r01"), rig="nope")


def test_rim_needs_the_fullface_builder():
    with pytest.raises(ValueError, match="rim pocket"):
        _build(stl_builder="parametric_apex")


def test_c26_keeps_its_blocks():
    c02 = next(c for c in load_sweep()["cases"] if c["id"] == "c02")
    p = build_C26_3d_params(c02)
    assert p["rig"] == "C26" and p["R_rim_m"] is None and p["gas_short"] == "Ar"
    assert p["run_name"] == "C26_c02"
    assert p["description"].endswith("12 slpm Ar (Conry et al. 2026 model)")


# ---------------- rendered deck ----------------

def _render(tmp_path, **kw) -> tuple[str, dict]:
    p = _build(**kw)
    out = tmp_path / f"{p['run_name']}.mfx"
    render_case(TEMPLATE, p, out)
    return out.read_text(), p


def test_deck_carries_the_rig_values(tmp_path):
    text, p = _render(tmp_path)
    for kw, val in (("ro_s0(1)", 7585.0), ("d_p0(1)", 822.0e-6), ("cgp_stat_wt(1)", 1.0),
                    ("ro_g0", p["rho_g_kg_m3"]), ("mu_g0", p["mu_g_pa_s"]),
                    ("ps_massflow_g(1)", p["ps_massflow_g_kg_s"]),
                    ("ps_v_g(1)", p["ps_v_g_m_s"]),
                    ("ic_psd_mean_dp(2,1)", 822.0e-6), ("ic_psd_stdev(2,1)", 10.3e-6),
                    ("imax", 23), ("jmax", 150), ("kmax", 23),
                    ("y_max", p["H_dom_m"])):
        m = re.search(rf"^\s*{re.escape(kw)}\s*=\s*(\S+)", text, re.M)
        assert m and float(m.group(1)) == pytest.approx(val, rel=1e-5), kw
    assert re.search(r"solids_model\(1\)\s*=\s*'CGP'", text)
    assert re.search(r"drag_type\s*=\s*'TGS'", text)
    assert "24.0 slpm N2" in text and "slpm Ar" not in text
    assert "RIM POCKET" in text and "sweep_C26" not in text


# Keywords the rig deck adds to the C26 set, each checked against the MFiX 23.2
# and 26.1.2 namelists (include/numerical_params.inc, 2026-11-05).
RIG_NEW_KEYWORDS = {"leq_it"}


def test_deck_keywords_are_the_verified_c26_set(tmp_path):
    """CLAUDE.md rule 1: the rig deck adds only RIG_NEW_KEYWORDS."""
    text, _ = _render(tmp_path)
    allowed = _keywords(V3D_DEM_TEMPLATE.read_text()) | C26_NEW_KEYWORDS | RIG_NEW_KEYWORDS
    assert not (_keywords(text) - allowed)
    c02 = next(c for c in load_sweep()["cases"] if c["id"] == "c02")
    out = tmp_path / "c26.mfx"
    render_case(TEMPLATE, build_C26_3d_params(c02, stl_builder="parametric_fullface",
                                              ps_momentum=True), out)
    assert _keywords(text) == _keywords(out.read_text()) | RIG_NEW_KEYWORDS


def test_pressure_sweep_cap_is_rig_only(tmp_path):
    """numerics.yaml spouted_bed_piv_rig_3d_numerics: LEQ_IT(1) = 200 on the rig
    deck, next to norm_g; the C26 deck keeps MFiX's default and has no such line."""
    block = _load_yaml(REPO_ROOT / "params" / "numerics.yaml")["spouted_bed_piv_rig_3d_numerics"]
    assert block == {"leq_it_pressure": 200}
    text, p = _render(tmp_path)
    assert p["leq_it_pressure"] == 200
    assert re.search(r"^  norm_g       = 0\.0\n(  #.*\n)+  leq_it\(1\)    = 200\n\n### Geometry", text, re.M)
    c02 = next(c for c in load_sweep()["cases"] if c["id"] == "c02")
    p26 = build_C26_3d_params(c02)
    out = tmp_path / "c26.mfx"
    render_case(TEMPLATE, p26, out)
    assert p26["leq_it_pressure"] is None and p26["max_nit"] == p["max_nit"]
    c26 = out.read_text()
    assert "leq_it" not in c26 and "  norm_g       = 0.0\n\n### Geometry" in c26


# ---------------- STL with the rim pocket ----------------

@pytest.fixture(scope="module")
def stl(tmp_path_factory, r01):
    path = tmp_path_factory.mktemp("rig") / "rig.stl"
    _, facts = build_cone_column_stl_fullface(
        R_c_m=r01["R_c_m"], R_t_m=r01["R_t_m"], cone_half_angle_deg=30.0,
        H_dom_m=r01["H_dom_m"], out_path=path, top_extend_m=r01["top_extend_m"],
        sagitta_max_m=r01["stl_apex_sagitta_max_m"], band_height_m=r01["stl_apex_band_height_m"],
        cell_half_m=0.5 * r01["dx_m"], nozzle_y_s_m=r01["ps_cell_y_s_m"],
        wall_offset_m=r01["stl_fullface_wall_offset_m"],
        R_rim_m=r01["R_rim_m"], y_rim_top_m=r01["y_rim_top_m"],
        R_glass_m=r01["R_glass_m"], y_glass_cone_m=r01["y_glass_cone_m"],
    )
    return _read(path)[1], facts


def _radii_at(tris: np.ndarray, y: float) -> np.ndarray:
    """Radii of the facet vertices at height y."""
    v = tris.reshape(-1, 3)
    return np.hypot(v[:, 0], v[:, 2])[np.isclose(v[:, 1], y)]


def test_rim_stl_is_watertight(stl):
    tris = stl[0]
    v = np.round(tris.reshape(-1, 3) * 1e9).astype(np.int64)
    _, idx = np.unique(v, axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    e = np.sort(np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]]), axis=1)
    _, counts = np.unique(e, axis=0, return_counts=True)
    assert np.all(counts == 2)


def test_rim_stl_profile(stl, r01):
    tris, facts = stl
    assert facts["n_theta"] == 80 and facts["sagitta_Rrim_m"] <= r01["stl_apex_sagitta_max_m"]
    assert facts["h_cone_m"] == pytest.approx(r01["h_cone_m"])
    # the rim band's bottom ring is at R_rim, the step has R_rim and R_c rings
    assert np.allclose(_radii_at(tris, facts["h_cone_m"]), r01["R_rim_m"])
    at_step = _radii_at(tris, 0.050)
    assert set(np.round(at_step, 7)) == {round(r01["R_rim_m"], 7), round(r01["R_c_m"], 7)}
    # the vertical glass bore has its two rings at the glass radius
    for y_ring in (facts["y_glass_join_m"], facts["y_glass_cone_m"]):
        assert np.allclose(_radii_at(tris, y_ring), r01["R_glass_m"], atol=1e-9)
    # every vertex lies on the recess line, glass bore, glass cone, band or column
    v = tris.reshape(-1, 3)
    y, r = v[:, 1], np.hypot(v[:, 0], v[:, 2])
    recess = (y > facts["y_collar_top_m"] - 1e-9) & (y < facts["y_glass_join_m"] + 1e-9)
    assert np.allclose(r[recess], r01["R_t_m"] + y[recess] * TAN30, atol=1e-9)
    glass = (y > facts["y_glass_cone_m"] - 1e-9) & (y < facts["h_cone_m"] + 1e-9)
    assert np.allclose(r[glass], r01["R_glass_m"] + (y[glass] - facts["y_glass_cone_m"]) * TAN30,
                       atol=1e-9)
    column = (y > 0.050 + 1e-9) & (r > 0.0)        # r = 0: the top cap's fan centre
    assert np.allclose(r[column], r01["R_c_m"], atol=1e-9)


def test_rim_step_is_the_only_new_horizontal_surface_and_faces_down(stl, r01):
    tris = stl[0]
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    flat = np.abs(n[:, 1]) > 1.0 - 1e-9
    y = tris[flat, 0, 1]
    # no ledge at the plug top: nothing flat between the bore floor and the step
    assert set(np.round(y, 7)) == {round(r01["y_nozzle_floor_m"], 7), 0.05,
                                   round(r01["H_dom_m"] + r01["top_extend_m"], 7)}
    assert np.all(n[flat][np.isclose(y, 0.05), 1] < 0.0)         # parcels cannot rest on it


def test_inside_solid_with_the_rim(r01):
    def inside(r, y):
        return bool(inside_fullface_solid(
            np.array([r]), np.array([y]), np.array([0.0]), r01["R_c_m"], r01["R_t_m"], 30.0,
            0.3596, r01["nozzle_half_width_m"], r01["y_nozzle_floor_m"],
            r01["R_rim_m"], r01["y_rim_top_m"], r01["R_glass_m"], r01["y_glass_cone_m"])[0])
    assert inside(27.0e-3, 49.0e-3)            # in the rim band, wider than the tube
    assert not inside(26.0e-3, 51.0e-3)        # above the step, inside the tube wall
    assert inside(25.0e-3, 51.0e-3)            # in the tube
    assert not inside(27.6e-3, 49.0e-3)        # outside the rim
    assert inside(8.0e-3, 13.0e-3)             # in the glass bore (r_wall = 8.155 mm)
    assert not inside(8.3e-3, 13.0e-3)         # outside it
    assert inside(17.0e-3, 30.0e-3)            # in the glass cone (r_wall = 17.25 mm)
    assert not inside(17.5e-3, 30.0e-3)        # outside it, inside the old one-cone wall
    assert not inside(7.3e-3, 10.0e-3)         # outside the recess (r_wall = 7.12 mm)


@pytest.mark.parametrize("kw,match", [
    ({"R_rim_m": 27.5e-3}, "go together"),
    ({"R_rim_m": 25.0e-3, "y_rim_top_m": 0.05}, "must be >"),
    ({"R_rim_m": 27.5e-3, "y_rim_top_m": 0.04}, "must lie between"),
    ({"R_rim_m": 27.5e-3, "y_rim_top_m": 0.05, "R_glass_m": 8.155e-3}, "go together"),
    ({"R_glass_m": 8.155e-3, "y_glass_cone_m": 14.25e-3}, "needs the rim"),
    ({"R_rim_m": 27.5e-3, "y_rim_top_m": 0.05, "R_glass_m": 8.155e-3,
      "y_glass_cone_m": 10.0e-3}, "lies below"),
])
def test_rim_arguments_rejected(tmp_path, r01, kw, match):
    with pytest.raises(ValueError, match=match):
        build_cone_column_stl_fullface(
            R_c_m=r01["R_c_m"], R_t_m=r01["R_t_m"], cone_half_angle_deg=30.0,
            H_dom_m=r01["H_dom_m"], out_path=tmp_path / "x.stl", top_extend_m=5.0e-3,
            sagitta_max_m=2.2e-5, band_height_m=r01["stl_apex_band_height_m"],
            cell_half_m=0.5 * r01["dx_m"], nozzle_y_s_m=-r01["dx_m"],
            wall_offset_m=r01["stl_fullface_wall_offset_m"], **kw)


# ---------------- CLI ----------------

def _restart_source(monkeypatch, tmp_path):
    """A rendered r01 run dir holding stand-ins for its restart state."""
    from src import run_C26_3d
    monkeypatch.setattr(sys, "argv", [
        "run_C26_3d", "--rig", "piv_rig", "--case", "r01", "--no-stl", "--out-root", str(tmp_path / "src")])
    run_C26_3d.main()
    source = tmp_path / "src" / "r01"
    for name in ("RIG_R01.RES", "RIG_R01_DES.RES", "RIG_R01.SP1", "VTU_FRAME_INDEX.TXT",
                 "PARTICLES.pvd", "RIG_R01_P_INLET.csv"):
        (source / name).write_text("state")
    return run_C26_3d, source


def _step_argv(source, tmp_path, *extra):
    return ["run_C26_3d", "--rig", "piv_rig", "--case", "r01", "--no-stl", "--restart-from", str(source),
            "--out-root", str(tmp_path / "out"), *extra]


def test_cli_restart_renders_the_step_down(monkeypatch, capsys, tmp_path):
    run_C26_3d, source = _restart_source(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", _step_argv(
        source, tmp_path, "--flow-slpm", "20", "--tstop", "5.0", "--run-dir-suffix", "_step20"))
    run_C26_3d.main()
    run_dir = tmp_path / "out" / "r01_step20"
    deck = (run_dir / "RIG_r01.mfx").read_text()
    assert "run_type    = 'RESTART_1'" in deck and "run_name    = 'RIG_r01'" in deck
    m = json.loads((run_dir / "manifest.json").read_text())
    old = json.loads((source / "manifest.json").read_text())
    assert m["run_type"] == "RESTART_1" and m["restart_from"] == str(source)
    assert m["flow_slpm"] == 20 and m["tstop_s"] == 5.0
    assert m["ps_massflow_g_kg_s"] == pytest.approx(old["ps_massflow_g_kg_s"] * 20 / 24)
    assert m["ps_v_g_m_s"] == pytest.approx(old["ps_v_g_m_s"] * 20 / 24)
    for name in ("RIG_R01.RES", "RIG_R01_DES.RES", "RIG_R01.SP1", "VTU_FRAME_INDEX.TXT",
                 "PARTICLES.pvd", "RIG_R01_P_INLET.csv"):
        assert (run_dir / name).read_text() == "state"


@pytest.mark.parametrize("extra", [
    ("--tstop", "5.0"),                                  # would overwrite the source's dir
    ("--tstop", "3.0", "--run-dir-suffix", "_step20"),   # not past the source's end
    ("--run-dir-suffix", "_step20"),                     # no end time at all
])
def test_cli_restart_refuses_bad_arguments(monkeypatch, capsys, tmp_path, extra):
    run_C26_3d, source = _restart_source(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", _step_argv(source, tmp_path, *extra))
    with pytest.raises(SystemExit):
        run_C26_3d.main()


def test_cli_restart_unfinished_keeps_the_end_time(monkeypatch, capsys, tmp_path):
    """A run that stopped early continues to its own tstop (3 s by default)."""
    run_C26_3d, source = _restart_source(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", _step_argv(
        source, tmp_path, "--restart-unfinished", "--run-dir-suffix", "_leq200"))
    run_C26_3d.main()
    run_dir = tmp_path / "out" / "r01_leq200"
    deck = (run_dir / "RIG_r01.mfx").read_text()
    assert "run_type    = 'RESTART_1'" in deck and "run_name    = 'RIG_r01'" in deck
    assert re.search(r"^  tstop       = 3\.0$", deck, re.M)
    m = json.loads((run_dir / "manifest.json").read_text())
    assert m["restart_unfinished"] and m["tstop_s"] == 3.0 and m["flow_slpm"] == 24
    assert (run_dir / "RIG_R01.RES").read_text() == "state"


@pytest.mark.parametrize("extra", [
    ("--restart-unfinished", "--tstop", "2.0", "--run-dir-suffix", "_x"),   # before the source's end
])
def test_cli_restart_unfinished_refuses_an_earlier_end(monkeypatch, capsys, tmp_path, extra):
    run_C26_3d, source = _restart_source(monkeypatch, tmp_path)
    monkeypatch.setattr(sys, "argv", _step_argv(source, tmp_path, *extra))
    with pytest.raises(SystemExit):
        run_C26_3d.main()


def test_cli_restart_unfinished_needs_a_source(monkeypatch, capsys, tmp_path):
    from src import run_C26_3d
    monkeypatch.setattr(sys, "argv", ["run_C26_3d", "--rig", "piv_rig", "--case", "r01", "--no-stl",
                                      "--restart-unfinished", "--out-root", str(tmp_path)])
    with pytest.raises(SystemExit):
        run_C26_3d.main()


def test_cli_restart_refuses_missing_state(monkeypatch, capsys, tmp_path):
    run_C26_3d, source = _restart_source(monkeypatch, tmp_path)
    (source / "RIG_R01_DES.RES").unlink()
    monkeypatch.setattr(sys, "argv", _step_argv(
        source, tmp_path, "--tstop", "5.0", "--run-dir-suffix", "_step20"))
    with pytest.raises(SystemExit, match="RIG_R01_DES.RES"):
        run_C26_3d.main()


def test_cli_writes_the_rig_cases(monkeypatch, capsys, tmp_path):
    from src import run_C26_3d
    monkeypatch.setattr(sys, "argv", [
        "run_C26_3d", "--rig", "piv_rig", "--case", "r02", "--out-root", str(tmp_path)])
    run_C26_3d.main()
    run_dir = tmp_path / "r02"
    m = json.loads((run_dir / "manifest.json").read_text())
    assert (run_dir / "RIG_r02.mfx").is_file() and (run_dir / "geometry_0001.stl").is_file()
    assert m["rig"] == "piv_rig" and m["flow_slpm"] == 26.5 and m["is_ofat_baseline"]
    assert m["stl_R_rim_m"] == pytest.approx(27.5e-3) and m["stl_n_bands_rim"] == 1
    assert m["stl_y_glass_cone_m"] == pytest.approx(14.252e-3, abs=1e-6)
    assert m["case"].startswith("PIV rig") and m["nranks"] == 4
    assert (run_dir / "gridmap.dat").read_text().splitlines()[0] == "2 1 2"
