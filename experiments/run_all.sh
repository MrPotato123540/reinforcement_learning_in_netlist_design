#!/usr/bin/env bash
# Run every experiment and the analysis.  Usage: bash experiments/run_all.sh [quick|full] [workers]
#   quick -> results/        (preliminary results)
#   full  -> results_full/   (separate folder: quick results are never mixed with, or skipped by, a full run)
# Every step uses --resume: if the run stops (power, sleep, Ctrl+C) the same command continues where it left off.
set -euo pipefail                      # -e: stop on error, -u: undefined variable is an error, -o pipefail: fail on any pipe stage
PROFILE=${1:-quick}                    # experiment profile from configs/experiments.yaml
WORKERS=${2:-$(nproc)}                 # parallel worker processes (one ABC instance each)
cd "$(dirname "$0")/.."
if [ "$PROFILE" = "quick" ]; then OUT=results; else OUT=results_$PROFILE; fi
step() { echo "[run_all] $(date '+%F %T') $1"; }
step "E1";     python experiments/e1_permutation.py    --profile "$PROFILE" --workers "$WORKERS" --resume --out "$OUT/e1"
step "E2/E4";  python experiments/e2e4_crosscircuit.py --profile "$PROFILE" --workers "$WORKERS" --resume --out "$OUT/e2e4"
step "E3";     python experiments/e3_percircuit.py     --profile "$PROFILE" --workers "$WORKERS" --resume --out "$OUT/e3"
step "E5";     python experiments/e5_openloop.py       --profile "$PROFILE" --workers "$WORKERS" --resume --out "$OUT/e5"
step "E6";     python experiments/e6_budget.py         --profile "$PROFILE" --workers "$WORKERS" --resume --out "$OUT/e6"
step "analiz"; python analysis/analyze.py --results "$OUT" --out "$OUT/report"
step "bitti"
