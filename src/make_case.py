"""Render an MFiX .mfx case file from a Jinja2 template plus a parameter dict.

The template is expected to use only MFiX keywords that have been confirmed
against the namelist reference of the release it targets (CLAUDE.md rule 1 --
no invented keywords).  All physical quantities in the ``params`` dict are SI;
the template simply substitutes them.

Shared by the case builders (src/make_case_c26.py):

    render_case(template_path, params, out_mfx_path) -> Path
    _load_yaml(path) -> dict
    _bed_height_from_inventory(mass_kg, rho_p, eps_s_bed, R_i, half_angle, R_c=None) -> float
    _uniform_axis(dx_m, length_m) -> list[float]
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Mapping

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

REPO_ROOT = Path(__file__).resolve().parent.parent
PARAMS_DIR = REPO_ROOT / "params"


def _load_yaml(path: Path) -> dict:
    with path.open("r") as f:
        return yaml.safe_load(f)


def render_case(
    template_path: Path, params: Mapping[str, object], out_mfx_path: Path
) -> Path:
    """Render ``template_path`` with ``params`` and write to ``out_mfx_path``.

    Uses StrictUndefined so a missing template variable is a hard error, not
    a silent empty string in a .mfx file.  Returns the output path.
    """
    template_path = Path(template_path)
    out_mfx_path = Path(out_mfx_path)
    env = Environment(
        loader=FileSystemLoader(str(template_path.parent)),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
    )
    tmpl = env.get_template(template_path.name)
    out_mfx_path.parent.mkdir(parents=True, exist_ok=True)
    out_mfx_path.write_text(tmpl.render(**dict(params)))
    return out_mfx_path


def _bed_height_from_inventory(
    mass_kg: float,
    rho_p_kg_m3: float,
    eps_s_bed: float,
    R_i_m: float,
    cone_half_angle_deg: float,
    R_c_m: float | None = None,
) -> float:
    """Static bed height [m] for a conical bed, derived from inventory.

    The vessel inner profile (above the orifice plane at y=0) is a cone
    r(y) = R_i + y*tan(theta) up to the cone top; with R_c_m=None this helper
    assumes the bed sits entirely in the cone.  When R_c_m is given, the profile continues as a cylinder of
    radius R_c above the cone top (y = (R_c - R_i)/tan(theta)); used for the
    loose PIC IC bed that extends above the cone (Day-10 R5).

    Bed volume in a frustum from y=0 (r=R_i) to y=h (r=r_h):
        V_frustum(h) = (pi*h/3) * (R_i^2 + R_i*r_h + r_h^2)
    with r_h = R_i + h*tan(theta).

    Setting V_frustum(h) = m_p / (rho_p * eps_s_bed) and solving for h
    numerically (bisection on 0 <= h <= 1 m).
    """
    tan_t = math.tan(math.radians(cone_half_angle_deg))
    v_target = mass_kg / (rho_p_kg_m3 * eps_s_bed)

    h_cone = None if R_c_m is None else (R_c_m - R_i_m) / tan_t

    def v_frustum(h: float) -> float:
        r_h = R_i_m + h * tan_t
        return (math.pi * h / 3.0) * (R_i_m * R_i_m + R_i_m * r_h + r_h * r_h)

    def v_at(h: float) -> float:
        if h_cone is None or h <= h_cone:
            return v_frustum(h)
        return v_frustum(h_cone) + math.pi * R_c_m * R_c_m * (h - h_cone)

    lo, hi = 0.0, 1.0
    if v_at(hi) < v_target:
        raise ValueError(
            "bed does not fit in a 1 m cone; check inventory / density / eps_s"
        )
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if v_at(mid) < v_target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-9:
            break
    return 0.5 * (lo + hi)


def _uniform_axis(dx_m: float, length_m: float) -> list[float]:
    """Return a flat per-cell size list [m] for a uniform-mesh axis.

    dx_m     : uniform cell size [m]
    length_m : total axis extent [m]

    The number of cells is round(length_m / dx_m); the function raises
    ValueError if the implied extent differs from length_m by more than
    one tenth of a cell (= 10 % of dx_m), which would indicate a
    bad user input (dx_m that does not divide length_m).
    """
    if dx_m <= 0.0 or length_m <= 0.0:
        raise ValueError("dx_m and length_m must both be positive")
    n = int(round(length_m / dx_m))
    if n < 1:
        raise ValueError(f"length_m {length_m} / dx_m {dx_m} rounds to 0 cells")
    implied = n * dx_m
    if abs(implied - length_m) > 0.1 * dx_m:
        raise ValueError(
            f"dx_m {dx_m} does not divide length_m {length_m} (implied "
            f"{implied} vs requested {length_m})"
        )
    return [dx_m] * n
