#!/usr/bin/env bash
# Run every experiment and the analysis.  Usage: bash experiments/run_all.sh [quick|full] [workers]
set -euo pipefail                      # -e: stop on error, -u: undefined variable is an error, -o pipefail: fail on any pipe stage
PROFILE=${1:-quick}                    # experiment profile from configs/experiments.yaml
WORKERS=${2:-$(nproc)}                 # parallel worker processes (one ABC instance each)
cd "$(dirname "$0")/.."
python experiments/e1_permutation.py   --profile "$PROFILE" --workers "$WORKERS" --resume
python experiments/e2e4_crosscircuit.py --profile "$PROFILE" --workers "$WORKERS" --resume
python experiments/e3_percircuit.py    --profile "$PROFILE" --workers "$WORKERS" --resume
python experiments/e5_openloop.py      --profile "$PROFILE" --workers "$WORKERS" --resume
python analysis/analyze.py --results results --out results/report
