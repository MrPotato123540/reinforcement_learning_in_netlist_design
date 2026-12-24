# SPDX-License-Identifier: MIT
"""Export one circuit twice as gate-level Verilog for the FPGA check / demo.

  <circuit>_resyn2.v : the circuit optimised with the resyn2 script
  <circuit>_agent.v  : the circuit optimised with the best recipe an RL agent found in E3

The recipe is read from E3 results (best_and over the chosen methods and all seeds). Both netlists
are checked for functional equivalence with ABC's ``cec`` and a Vivado Tcl script is written that
synthesises each of them out of context for the KV260 (K26) device and prints the LUT counts.

Usage: python scripts/export_demo.py --circuit cv32e40p_decoder --results results_full --out demo
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMDS = ["balance", "rewrite", "rewrite -z", "refactor", "refactor -z", "resub", "resub -z"]
SHORT = ["b", "rw", "rwz", "rf", "rfz", "rs", "rsz"]
RESYN2 = [0, 1, 3, 0, 1, 2, 0, 4, 2, 0]
RL = ["dqn", "double_dqn", "dueling_ddqn", "ddql"]
PART = "xck26-sfvc784-2LV-c"          # Kria K26 SOM (KV260)


def abc(abc_bin: str, script: str) -> str:
    out = subprocess.run([abc_bin, "-q", script], capture_output=True, text=True, check=True)
    return out.stdout + out.stderr


def export(abc_bin: str, aig: Path, recipe: list[int], vfile: Path, module: str) -> str:
    script = f"read {aig}; strash; " + "; ".join(CMDS[a] for a in recipe) + f"; print_stats; write_verilog {vfile}"
    stats = re.sub(r"\x1b\[[0-9;]*m", "", abc(abc_bin, script).strip().splitlines()[-1])   # drop colour codes
    stats = stats.split(":", 1)[-1].strip()
    text = vfile.read_text()
    text = re.sub(r"^module\s+\S+", f"module {module}", text, count=1, flags=re.M)   # clean module name
    text = re.sub(r"^// Benchmark .*\n", f"// {module}: written by ABC (scripts/export_demo.py)\n", text, count=1, flags=re.M)
    vfile.write_text(text)
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--circuit", default="cv32e40p_decoder")
    ap.add_argument("--results", type=Path, default=ROOT / "results_full")
    ap.add_argument("--methods", default=",".join(RL), help="comma-separated E3 methods to take the recipe from")
    ap.add_argument("--abc", default="abc", help="ABC binary")
    ap.add_argument("--out", type=Path, default=ROOT / "demo")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    methods = args.methods.split(",")
    recs = [json.loads(l) for l in (args.results / "e3" / "runs.jsonl").read_text().splitlines() if l.strip()]
    recs = [r for r in recs if r["circuit_name"] == args.circuit and r["method"] in methods]
    if not recs:
        raise SystemExit(f"no E3 records for {args.circuit} with methods {methods}")
    best = min(recs, key=lambda r: (r["best_and"], r["best_levels"]))
    aig = (ROOT / "data" / "aig" / "blogic" / f"{args.circuit}.aig").resolve()
    c = args.circuit
    s_r = export(args.abc, aig, RESYN2, args.out / f"{c}_resyn2.v", f"{c}_resyn2")
    s_a = export(args.abc, aig, best["best_recipe"], args.out / f"{c}_agent.v", f"{c}_agent")
    cec = abc(args.abc, f"cec {args.out / f'{c}_resyn2.v'} {args.out / f'{c}_agent.v'}").strip().splitlines()[-1]
    info = (f"devre      : {c}\n"
            f"resyn2     : {' '.join(SHORT[a] for a in RESYN2)}\n"
            f"             {s_r}\n"
            f"ajan       : {best['method']} (tohum {best['seed']}): {' '.join(SHORT[a] for a in best['best_recipe'])}\n"
            f"             {s_a}\n"
            f"esdegerlik : {cec}\n")
    (args.out / "recipe.txt").write_text(info)
    print(info)
    tcl = f"""# Vivado: synthesise both netlists out of context for the K26 device and compare LUT counts.
# Usage: vivado -mode batch -source lut_check.tcl   (run inside this folder)
set results {{}}
foreach top {{{c}_resyn2 {c}_agent}} {{
    read_verilog $top.v
    synth_design -top $top -part {PART} -mode out_of_context
    report_utilization -file ${{top}}_util.txt
    set luts [llength [get_cells -hierarchical -filter {{PRIMITIVE_GROUP == LUT}}]]
    lappend results "$top : $luts LUT"
    close_design
}}
puts "\\n==================== LUT karsilastirmasi ===================="
foreach r $results {{ puts $r }}
puts "============================================================="
"""
    (args.out / "lut_check.tcl").write_text(tcl)
    print(f"Vivado icin dosyalar: {args.out}/ ({c}_resyn2.v, {c}_agent.v, lut_check.tcl)")


if __name__ == "__main__":
    main()
