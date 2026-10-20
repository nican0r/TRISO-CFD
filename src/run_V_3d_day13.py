"""Generate the Day-13 Case-D parametric sweep (OFAT off the Day-10 PIC baseline).

Writes, for each of 12 sweep cases:
  cases/D_sweep13/case_NN/V_3d_sweep.mfx       - rendered .mfx (Day-10 PIC template)
  cases/D_sweep13/case_NN/geometry_0001.stl    - vessel inner-wall STL (identical to Day-10)
  cases/D_sweep13/case_NN/manifest.json        - case provenance (axis, value, rho_g, mu_g, ...)
  cases/D_sweep13/case_NN/run.sh               - local MFiX runner

and a sweep-level manifest at cases/D_sweep13/manifest.json plus a
cases/D_sweep13/submit.sh that holds the exact AWS Batch array submission
command.  Does NOT launch MFiX and does NOT submit to Batch; invoke run.sh
or submit.sh explicitly.

The sweep enumeration (axes + values + baseline) is loaded from
params/sweep_V_3d.yaml; gas properties for each gas case are evaluated
through src/gasprops.py (Cantera gri30); particle density for the UO2
real-kernel case is read from params/particles.yaml case_D_uo2.
"""

from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.gasprops import gas_props
from src.make_case import (
    REPO_ROOT,
    _load_yaml,
    PARAMS_DIR,
    build_V_3d_params,
    render_case,
)
from src.make_stl import build_spouted_bed_stl_implicit

MFIX_SOLVER = "/Users/nelsonpereira/mamba/envs/mfix-26.1.2/bin/mfixsolver"

DEFAULT_TEMPLATE = REPO_ROOT / "cases" / "V_3d" / "template.mfx.j2"
DEFAULT_SWEEP_DIR = REPO_ROOT / "cases" / "D_sweep13"
MFX_NAME = "V_3d_sweep.mfx"
RUN_NAME = "V_3d_sweep"
TSTOP_S = 5.5


@dataclass(frozen=True)
class SweepCase:
    """One row of the OFAT sweep table.

    axis       : one of {"baseline","flow","gas","density","drag","restitution"}
    label      : short human-readable label for the fan-plot legend
    U_over_U_ms: dimensionless flow ratio [-]
    U_in_m_s   : orifice jet velocity [m/s]
    gas_case   : key in params/gases.yaml
    rho_p_kg_m3: particle density [kg/m^3]
    drag_type  : MFiX DRAG_TYPE token
    mppic_coeff_en1: PIC parcel-parcel damping [-]
    """

    axis: str
    label: str
    U_over_U_ms: float
    U_in_m_s: float
    gas_case: str
    rho_p_kg_m3: float
    drag_type: str
    mppic_coeff_en1: float


def _enumerate_sweep() -> list[SweepCase]:
    """Build the 12-case OFAT sweep from params/sweep_V_3d.yaml.

    Case 00 is the baseline (replica of Day-10 PIC); every other case
    perturbs exactly one axis from the baseline.
    """
    sweep = _load_yaml(PARAMS_DIR / "sweep_V_3d.yaml")["day13"]
    base = sweep["baseline"]
    axes = sweep["axes"]
    particles = _load_yaml(PARAMS_DIR / "particles.yaml")

    rho_zro2 = float(particles["case_V"]["rho_p_kg_per_m3"])
    rho_uo2 = float(particles["case_D_uo2"]["rho_p_kg_per_m3"])
    density_lookup = {int(rho_zro2): rho_zro2, int(rho_uo2): rho_uo2}

    U_ms = float(axes["flow"]["U_ms_m_s"])
    DC_over_DI = float(axes["flow"]["Dc_over_Di"])
    U_in_per_ratio = U_ms * DC_over_DI * DC_over_DI  # m/s per unit of U/U_ms

    def U_in_from_ratio(ratio: float) -> float:
        return float(ratio) * U_in_per_ratio

    base_ratio = float(base["U_over_U_ms"])
    base_U_in = float(base["U_in_m_s"])
    base_gas = str(base["gas_case"])
    base_rho = float(base["rho_p_kg_m3"])
    base_drag = str(base["drag_type"])
    base_en1 = float(base["mppic_coeff_en1"])

    cases: list[SweepCase] = [
        SweepCase(
            axis="baseline",
            label=f"baseline (U/U_ms={base_ratio:.1f}, air@25C)",
            U_over_U_ms=base_ratio,
            U_in_m_s=base_U_in,
            gas_case=base_gas,
            rho_p_kg_m3=base_rho,
            drag_type=base_drag,
            mppic_coeff_en1=base_en1,
        ),
    ]

    # Flow axis: every value except the baseline ratio.
    for r in axes["flow"]["values_over_U_ms"]:
        r = float(r)
        if abs(r - base_ratio) < 1e-6:
            continue
        cases.append(SweepCase(
            axis="flow",
            label=f"U/U_ms={r:.1f}",
            U_over_U_ms=r,
            U_in_m_s=U_in_from_ratio(r),
            gas_case=base_gas,
            rho_p_kg_m3=base_rho,
            drag_type=base_drag,
            mppic_coeff_en1=base_en1,
        ))

    # Gas axis: every non-baseline gas case.
    for g in axes["gas"]["values"]:
        if g == base_gas:
            continue
        cases.append(SweepCase(
            axis="gas",
            label=f"gas={g}",
            U_over_U_ms=base_ratio,
            U_in_m_s=base_U_in,
            gas_case=str(g),
            rho_p_kg_m3=base_rho,
            drag_type=base_drag,
            mppic_coeff_en1=base_en1,
        ))

    # Density axis.
    for rho in axes["density"]["values_kg_m3"]:
        rho = float(rho)
        if abs(rho - base_rho) < 1e-6:
            continue
        if int(rho) not in density_lookup:
            raise ValueError(
                f"density {rho} not in params/particles.yaml case_V/case_D_uo2"
            )
        cases.append(SweepCase(
            axis="density",
            label=f"rho_p={rho:.0f} kg/m^3",
            U_over_U_ms=base_ratio,
            U_in_m_s=base_U_in,
            gas_case=base_gas,
            rho_p_kg_m3=rho,
            drag_type=base_drag,
            mppic_coeff_en1=base_en1,
        ))

    # Drag axis.
    for d in axes["drag"]["values"]:
        if d == base_drag:
            continue
        cases.append(SweepCase(
            axis="drag",
            label=f"drag={d}",
            U_over_U_ms=base_ratio,
            U_in_m_s=base_U_in,
            gas_case=base_gas,
            rho_p_kg_m3=base_rho,
            drag_type=str(d),
            mppic_coeff_en1=base_en1,
        ))

    # Restitution axis.
    for e in axes["restitution"]["values"]:
        e = float(e)
        if abs(e - base_en1) < 1e-6:
            continue
        cases.append(SweepCase(
            axis="restitution",
            label=f"en1={e:.2f}",
            U_over_U_ms=base_ratio,
            U_in_m_s=base_U_in,
            gas_case=base_gas,
            rho_p_kg_m3=base_rho,
            drag_type=base_drag,
            mppic_coeff_en1=e,
        ))

    return cases


def _apply_overrides(params: dict[str, Any], case: SweepCase,
                      gases: dict) -> None:
    """Overlay case-specific knobs on top of the Day-10 default params.

    build_V_3d_params already honours gas_case + drag_type via its kwargs;
    this helper handles rho_p and mppic_coeff_en1, both of which are not
    exposed by build_V_3d_params because they are PIC-closure defaults.
    All three physical quantities (rho_p, rho_g, mu_g) are then confirmed
    in the manifest so a reader can verify provenance without re-opening
    gases.yaml.
    """
    params["rho_p_kg_m3"] = float(case.rho_p_kg_m3)
    params["mppic_coeff_en1"] = float(case.mppic_coeff_en1)
    # rho_g/mu_g are already set by build_V_3d_params via gas_case; echo
    # the Cantera values back into the manifest for provenance only.
    gc = gases["cases"][case.gas_case]
    rho_g, mu_g = gas_props(gc["T_K"], gases["pressure_Pa"], gc["composition"])
    params["rho_g_kg_m3"] = float(rho_g)
    params["mu_g_pa_s"] = float(mu_g)


def _write_runner(run_dir: Path, mfx_name: str) -> Path:
    script = run_dir / "run.sh"
    lines = [
        "#!/usr/bin/env bash",
        "# Auto-generated by src/run_V_3d_day13.py",
        "set -euo pipefail",
        f'MFIX="{MFIX_SOLVER}"',
        f'cd "{run_dir}"',
        f'"$MFIX" -f "{mfx_name}" > run.log 2>&1',
        "",
    ]
    script.write_text("\n".join(lines))
    script.chmod(0o755)
    return script


def _write_submit_sh(sweep_dir: Path, n_cases: int) -> Path:
    """Write a one-shot AWS Batch submit command for the sweep.

    The command is NOT executed; the file is a reproducible record of
    what to run.  Day-13 user instruction: "setup the aws jobs but don't
    run them yet".
    """
    script = sweep_dir / "submit.sh"
    lines = [
        "#!/usr/bin/env bash",
        "# AWS Batch array submission for the Day-13 D_sweep13 sweep.",
        "# Generated by src/run_V_3d_day13.py; do not launch unless the",
        "# sweep is ready to go.  See notes/day13_summary.md for runbook.",
        "set -euo pipefail",
        f'REPO_ROOT="{sweep_dir.parent.parent}"',
        'cd "$REPO_ROOT"',
        "",
        "# Dry-run first (prints the plan without touching S3 or Batch):",
        ".venv/bin/python -m src.aws.submit \\",
        f"    --array-root cases/D_sweep13 \\",
        f"    --array-size {n_cases} \\",
        f'    --mfx {MFX_NAME} \\',
        '    --job-name d13-sweep \\',
        '    --vcpu 16 --memory 30000 \\',
        '    --dry-run',
        "",
        "# Real submission (uncomment to launch):",
        "# .venv/bin/python -m src.aws.submit \\",
        f"#     --array-root cases/D_sweep13 \\",
        f"#     --array-size {n_cases} \\",
        f'#     --mfx {MFX_NAME} \\',
        '#     --job-name d13-sweep \\',
        '#     --vcpu 16 --memory 30000',
        "",
    ]
    script.write_text("\n".join(lines))
    script.chmod(0o755)
    return script


def materialize_sweep(template: Path, sweep_dir: Path,
                       tstop_s: float, dry_run: bool,
                       stl_source: Path | None) -> list[dict]:
    """Write every case directory + the sweep-level manifest.

    If ``stl_source`` is given and exists, each case STL is copied from
    there (fast; the geometry is identical across all 12 cases).  Otherwise
    the first case generates the STL from scratch and the remaining 11
    copy it from the first.  Returns the per-case manifest list.
    """
    if not dry_run:
        sweep_dir.mkdir(parents=True, exist_ok=True)
    cases = _enumerate_sweep()
    gases = _load_yaml(PARAMS_DIR / "gases.yaml")
    manifests: list[dict] = []
    master_stl: Path | None = None

    for idx, case in enumerate(cases):
        case_dir = sweep_dir / f"case_{idx:02d}"
        if not dry_run:
            case_dir.mkdir(parents=True, exist_ok=True)
        mfx_path = case_dir / MFX_NAME

        params = build_V_3d_params(
            U_in_m_s=case.U_in_m_s,
            tstop_s=tstop_s,
            run_name=RUN_NAME,
            description=(
                f"Day-13 sweep case_{idx:02d} axis={case.axis} "
                f"U_in={case.U_in_m_s:.3f} m/s "
                f"gas={case.gas_case} rho_p={case.rho_p_kg_m3:.0f} kg/m^3 "
                f"drag={case.drag_type} en1={case.mppic_coeff_en1:.2f}"
            ),
            drag_type=case.drag_type,
            gas_case=case.gas_case,
        )
        _apply_overrides(params, case, gases)
        stl_path = case_dir / params["stl_filename"]

        manifest: dict[str, Any] = {
            "sweep": "D_sweep13",
            "case_index": idx,
            "axis": case.axis,
            "label": case.label,
            "U_over_U_ms": case.U_over_U_ms,
            "U_in_m_s": case.U_in_m_s,
            "bc_v_g_mi_m_s": params["bc_v_g_mi_m_s"],
            "gas_case": case.gas_case,
            "rho_g_kg_m3": params["rho_g_kg_m3"],
            "mu_g_pa_s": params["mu_g_pa_s"],
            "rho_p_kg_m3": params["rho_p_kg_m3"],
            "drag_type": params["drag_type"],
            "mppic_coeff_en1": params["mppic_coeff_en1"],
            "tstop_s": params["tstop_s"],
            "imax": params["imax"],
            "jmax": params["jmax"],
            "kmax": params["kmax"],
            "n_cells_total": params["imax"] * params["jmax"] * params["kmax"],
            "H_static_m": params["H_static_m"],
            "H_dom_m": params["H_dom_m"],
            "L_stub_m": params["L_stub_m"],
            "R_i_m": params["R_i_m"],
            "R_stub_m": params["R_stub_m"],
            "mfx": mfx_path.name,
            "stl": stl_path.name,
        }
        manifests.append(manifest)

        if dry_run:
            continue

        # STL: reuse the Day-10 shell geometry for every case (same vessel).
        if master_stl is None and stl_source and stl_source.exists():
            shutil.copyfile(stl_source, stl_path)
            master_stl = stl_path
        elif master_stl is None:
            build_spouted_bed_stl_implicit(
                R_c_m=params["R_c_m"],
                R_i_m=params["R_i_m"],
                cone_half_angle_deg=params["cone_half_angle_deg"],
                H_dom_m=params["H_dom_m"],
                L_stub_m=params["L_stub_m"],
                dx_sample_m=params["dx_sample_m"],
                out_path=stl_path,
                top_extend_m=5.0e-3,
                R_stub_m=params["R_stub_m"],
                taper_length_m=params["taper_length_m"],
            )
            master_stl = stl_path
        else:
            shutil.copyfile(master_stl, stl_path)

        render_case(template, params, mfx_path)
        (case_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
        _write_runner(case_dir, mfx_path.name)

    return manifests


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    p.add_argument("--sweep-dir", type=Path, default=DEFAULT_SWEEP_DIR)
    p.add_argument("--tstop", type=float, default=TSTOP_S,
                   help=f"simulated end time [s] (default {TSTOP_S})")
    p.add_argument("--stl-source", type=Path,
                   default=REPO_ROOT / "cases" / "V_3d" / "day10"
                           / "geometry_0001.stl",
                   help="copy this STL into every case dir if it exists")
    p.add_argument("--dry-run", action="store_true",
                   help="print the sweep plan and exit (no files written)")
    args = p.parse_args()

    manifests = materialize_sweep(
        template=args.template,
        sweep_dir=args.sweep_dir,
        tstop_s=args.tstop,
        dry_run=args.dry_run,
        stl_source=args.stl_source,
    )

    sweep_manifest = {
        "sweep": "D_sweep13",
        "mfx_file": MFX_NAME,
        "tstop_s": args.tstop,
        "n_cases": len(manifests),
        "cases": manifests,
    }
    if args.dry_run:
        print(json.dumps(sweep_manifest, indent=2))
        return

    (args.sweep_dir / "manifest.json").write_text(
        json.dumps(sweep_manifest, indent=2)
    )
    _write_submit_sh(args.sweep_dir, len(manifests))
    print(json.dumps(sweep_manifest, indent=2))
    print(f"wrote sweep manifest: {args.sweep_dir / 'manifest.json'}")
    print(f"wrote submit script: {args.sweep_dir / 'submit.sh'}")


if __name__ == "__main__":
    main()
