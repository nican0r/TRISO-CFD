#!/usr/bin/env bash
set -euo pipefail
MFIX="/Users/nelsonpereira/mamba/envs/mfix-26.1.2/bin/mfixsolver"
cd "/Users/nelsonpereira/Documents/GitHub/Personal_Projects/Nuclear/TRISO-CFD/cases/V_3d/day11_smoke"
"$MFIX" -f "V_3d_dem.mfx" > run.log 2>&1
