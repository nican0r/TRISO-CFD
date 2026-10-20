#!/usr/bin/env bash
set -euo pipefail
cd "/Users/nelsonpereira/Documents/GitHub/Personal_Projects/Nuclear/TRISO-CFD/cases/D_sweep13_smoke_case00"
"/Users/nelsonpereira/mamba/envs/mfix-26.1.2/bin/mpirun" -np 5 "/Users/nelsonpereira/mamba/envs/mfix-26.1.2/bin/mfixsolver_dmp" -f "V_3d_sweep.mfx" > run.log 2>&1
