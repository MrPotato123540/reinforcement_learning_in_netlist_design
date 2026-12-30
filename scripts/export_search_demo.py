# SPDX-License-Identifier: MIT
"""Export the best MCTS and random-search recipes as Verilog for place and route.

For each circuit and method the best recipe of the five E6 runs with 2000 evaluations is used, i.e. the
best of 10,000 evaluations. This matches the DQN-family recipes (20 E3 runs x 500 evaluations). Every
netlist is checked against the resyn2 version with ABC's ``cec``.

Usage: python scripts/export_search_demo.py --results results_full --abc abc --out demo_search
Then, in the Vivado Tcl shell, inside the output folder: source vivado_search.tcl
"""
import argparse, json, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_demo import RESYN2, abc, export

ap = argparse.ArgumentParser()
ap.add_argument("--results", type=Path, default=Path("results_full"))
ap.add_argument("--aig", type=Path, default=Path("data/aig/blogic"))
ap.add_argument("--abc", default="abc")
ap.add_argument("--out", type=Path, default=Path("demo_search"))
a = ap.parse_args()
R = [json.loads(l) for l in (a.results / "e6" / "runs.jsonl").read_text().splitlines() if l.strip()]
total = {"mcts": 0, "random_search": 0}
for c in sorted({r["circuit_name"] for r in R}):
    d = a.out / c
    d.mkdir(parents=True, exist_ok=True)
    aig = (a.aig / f"{c}.aig").resolve()
    export(a.abc, aig, RESYN2, d / f"{c}_resyn2.v", f"{c}_resyn2")
    for m, short in (("mcts", "mcts"), ("random_search", "random")):
        q = [r for r in R if r["circuit_name"] == c and r["method"] == m and r["evals"] == 2000]
        b = min(q, key=lambda r: (r["best_and"], r["best_levels"]))
        s = export(a.abc, aig, b["best_recipe"], d / f"{c}_{short}.v", f"{c}_{short}")
        cec = abc(a.abc, f"cec {d / f'{c}_resyn2.v'} {d / f'{c}_{short}.v'}")
        if "equivalent" not in cec or "NOT" in cec:
            raise SystemExit(f"{c} {m}: equivalence check failed\n{cec}")
        n = int(s.split("and =")[1].split()[0])
        total[m] += n
        print(f"{c:28s} {short:7s} recorded {b['best_and']:6d}  exported {n:6d}  {'OK' if n == b['best_and'] else 'MISMATCH'}  equivalent")
print("Total AND:", total, "(expected: mcts 18660, random_search 18802)")
shutil.copy(Path(__file__).with_name("vivado_search.tcl"), a.out / "vivado_search.tcl")
