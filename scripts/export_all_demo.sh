#!/usr/bin/env bash
# Export every E3 BLogic circuit twice (resyn2 / best DQN-family recipe) for the Vivado evaluation.
# Usage: bash scripts/export_all_demo.sh [results_dir]      -> demo_all/ and demo_all.zip
set -euo pipefail
RES=${1:-results_full}
cd "$(dirname "$0")/.."
rm -rf demo_all && mkdir -p demo_all
for c in blogic_gpio cv32e40p_compressed_decoder cv32e40p_alu_div blogic_i2c_master \
         blogic_uart cv32e40p_decoder blogic_timer cv32e40p_alu; do
    python scripts/export_demo.py --circuit "$c" --results "$RES" --out "demo_all/$c" > /dev/null
    rm -f "demo_all/$c/lut_check.tcl"                       # replaced by the common vivado_eval.tcl
    cat "demo_all/$c/recipe.txt" >> demo_all/abc_summary.txt
    echo >> demo_all/abc_summary.txt
    echo "[export] $c tamam"
done
cp scripts/vivado_eval.tcl demo_all/
rm -f demo_all.zip && zip -qr demo_all.zip demo_all
echo "[export] hazir: demo_all.zip ($(du -h demo_all.zip | cut -f1))"
