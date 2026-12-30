# SPDX-License-Identifier: MIT
"""Significance tests and totals quoted in the paper that analyze.py does not report.

  1. paired Wilcoxon tests over the 40 (circuit, seed) pairs, with a Holm correction over all 52 tests
  2. the same comparisons over circuits only (seed averages, n = 8), Holm over the four agents
  3. equal-budget totals: best of 10,000 evaluations per module, AND and LUT counts
  4. single-run totals and stuck repetitions of the ``drills`` agents

Usage: python analysis/paper_tests.py --results results_full
"""
from __future__ import annotations

import argparse
import csv
import json
from itertools import groupby
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

AGENTS = ["dqn", "double_dqn", "dueling_ddqn", "ddql"]
DECODER = "cv32e40p_decoder"


def read(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def gain(a, ref):
    return 100.0 * (ref - a) / ref


def matrix(rows):
    """{(circuit, seed): value} -> (circuit names, circuits x 5 seeds array)."""
    names = sorted({c for c, _ in rows})
    return names, np.array([[rows[c, s] for s in range(5)] for c in names])


def p_pairs(a, b):
    return 1.0 if np.allclose(a, b) else float(wilcoxon(a.ravel(), b.ravel(), zero_method="zsplit").pvalue)


def p_circuits(diff):
    d = diff.mean(axis=1)
    return float(wilcoxon(d).pvalue) if np.any(d) else 1.0


def holm(p):
    out, running = {}, 0.0
    for i, k in enumerate(sorted(p, key=p.get)):
        running = max(running, min(1.0, (len(p) - i) * p[k]))
        out[k] = running
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=Path("results_full"))
    root = ap.parse_args().results
    e2, e3, e6 = read(root / "e2e4/eval.jsonl"), read(root / "e3/runs.jsonl"), read(root / "e6/runs.jsonl")
    fresh = read(root / "report/random_fresh_noise.jsonl")

    def policy(agent, state, group, variant="base"):
        return matrix({(r["circuit_name"], r["seed"]): gain(r["policy_and"], r["resyn2_and"]) for r in e2
                       if (r["agent"], r["state_mode"], r["set"], r["variant"]) == (agent, state, group, variant)})

    def random_fresh(agent, group):
        return matrix({(r["circuit"], r["seed"]): np.mean([gain(x, r["resyn2_and"]) for x in r["policy_and"]])
                       for r in fresh if r["agent"] == agent and r["set"] == group})[1]

    def search(rows, method, evals=None):
        return matrix({(r["circuit_name"], r["seed"]): gain(r["best_and"], r["resyn2_and"]) for r in rows
                       if r["method"] == method and evals in (None, r["evals"])})[1]

    pairs, circuits = {}, {}

    def compare(label, agent, a, b):
        pairs[label, agent] = (float((a - b).mean()), p_pairs(a, b))
        if len(a) == 8:
            circuits.setdefault(label, {})[agent] = p_circuits(a - b)

    for ag in AGENTS:
        for group in ("epfl_train", "epfl_holdout", "blogic"):
            names, full = policy(ag, "full", group)
            compare(f"full - time, {group}", ag, full, policy(ag, "time", group)[1])
            if group != "epfl_holdout":
                compare(f"full - random (fresh noise), {group}", ag, full, random_fresh(ag, group))
        keep = [i for i, c in enumerate(names) if c != DECODER]
        time = policy(ag, "time", "blogic")[1]
        reg = policy(ag, "full", "blogic", "reg")[1]
        compare("full - time, blogic without decoder", ag, full[keep], time[keep])
        compare("full+reg - full, blogic", ag, reg, full)
        compare("full+reg - time, blogic", ag, reg, time)
        compare("full - random (original), epfl_train", ag, policy(ag, "full", "epfl_train")[1],
                policy(ag, "random", "epfl_train")[1])
        for m in ("random_search", "mcts"):
            compare(f"agent - {m}, 500 evaluations", ag, search(e3, ag), search(e3, m))
        compare("PPO - agent, 500 evaluations", ag, search(e3, "ppo"), search(e3, ag))
    for m in ("random_search", "mcts"):
        for n in (1000, 2000):
            compare(f"DDQL (500) - {m} ({n})", "ddql", search(e3, "ddql"), search(e6, m, n))

    corrected = holm({k: v[1] for k, v in pairs.items()})
    print(f"1) {len(pairs)} tests over (circuit, seed) pairs; difference in percentage points")
    for k in sorted(pairs):
        print(f"   {k[0]:48s} {k[1]:13s} {pairs[k][0]:7.2f}  p={pairs[k][1]:.3g}  Holm={corrected[k]:.3g}")
    sig = [k for k in pairs if pairs[k][1] < 0.05]
    print(f"   significant before correction: {len(sig)}, largest corrected value among them: "
          f"{max(corrected[k] for k in sig):.4f}")

    print("2) tests over circuits (n = 8), Holm over the four agents")
    for label, p in circuits.items():
        if len(p) == 4:
            h = holm(p)
            print(f"   {label:48s} " + "  ".join(f"{a}: {p[a]:.3f}/{h[a]:.3f}" for a in AGENTS))

    ref = {r["circuit_name"]: r["resyn2_and"] for r in e3}
    total = sum(ref.values())
    best = {"DQN family": lambda c: min(r["best_and"] for r in e3 if r["circuit_name"] == c and r["method"] in AGENTS)}
    for m in ("mcts", "random_search"):
        best[m] = lambda c, m=m: min(r["best_and"] for r in e6
                                     if (r["circuit_name"], r["method"], r["evals"]) == (c, m, 2000))
    luts = {}
    for name in ("vivado_8_modules.csv", "vivado_8_modules_search.csv"):
        for r in csv.DictReader((root / "report" / name).open()):
            luts.setdefault(r["version"], {})[r["circuit"]] = int(r["luts"])
    lut_ref = sum(luts["resyn2"].values())
    print(f"3) best of 10,000 evaluations per module; resyn2: {total} ANDs, {lut_ref} LUTs")
    for m, v in (("DQN family", "agent"), ("mcts", "mcts"), ("random_search", "random")):
        a, n = sum(best[m](c) for c in ref), sum(luts[v].values())
        alu = "cv32e40p_alu"
        wo = gain(n - luts[v][alu], lut_ref - luts["resyn2"][alu])
        print(f"   {m:14s} ANDs {a} (-{gain(a, total):.1f}%)  LUTs {n} (-{gain(n, lut_ref):.1f}%, without the ALU -{wo:.1f}%)")

    one = [gain(sum(r["best_and"] for r in e3 if r["method"] == a and r["seed"] == s), total)
           for a in AGENTS for s in range(5)]
    print(f"4) single DQN-family run, total ANDs: -{np.mean(one):.1f}% ({min(one):.1f} to {max(one):.1f})")
    for st in ("full", "random", "drills"):
        runs = [max(len(list(g)) for _, g in groupby(r["policy_recipe"])) for r in e2
                if r["state_mode"] == st and r["variant"] == "base"]
        print(f"   {st:7s} same command at least 8 times in a row: {sum(x >= 8 for x in runs)} of {len(runs)}")


if __name__ == "__main__":
    main()
