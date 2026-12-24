# SPDX-License-Identifier: MIT
"""Rough wall-clock estimate of a profile before starting a long run.

Measures the cost of one recipe evaluation (load + 10 ABC transformations) on every circuit the
profile uses, multiplies by the number of evaluations each experiment performs and divides by the
number of workers. RL agents get a fixed per-episode overhead for network updates. The result is an
estimate (+-50 %), meant to answer "will it finish overnight?".

Usage: python scripts/estimate_time.py --profile full --workers 8
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lsrl.abc_backend import make_backend  # noqa: E402
from lsrl.utils import select_circuits  # noqa: E402

RL_OVERHEAD = 0.03     # s per training episode (10 gradient steps of a small MLP on one CPU thread)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", default="full")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--repeats", type=int, default=3, help="random recipes timed per circuit")
    args = ap.parse_args()
    cfg = yaml.safe_load((ROOT / "configs" / "experiments.yaml").read_text())
    P = {k: v[args.profile] for k, v in cfg.items() if k != "common"}
    L = cfg["common"]["horizon"]
    backend = make_backend("abc_py")
    rng = np.random.default_rng(0)
    cost: dict[str, float] = {}

    def t_eval(c: dict) -> float:
        if c["name"] not in cost:
            t0 = time.perf_counter()
            for _ in range(args.repeats):
                backend.load(c["abs_path"])
                for a in rng.integers(0, 7, size=L):
                    backend.apply(int(a))
                backend.stats()
            cost[c["name"]] = (time.perf_counter() - t0) / args.repeats
            print(f"  {c['name']:32s} {c['num_and']:7d} AND  {cost[c['name']]:7.3f} s/recipe", flush=True)
        return cost[c["name"]]

    print("Recipe evaluation cost per circuit:")
    est: dict[str, tuple[float, float]] = {}     # experiment -> (total CPU s, longest single job s)

    e = P["e1_permutation"]
    cs = select_circuits(e["circuits"], max_and=e["max_and"])
    jobs = [e["n_perm"] * t_eval(c) for c in cs]
    est["E1"] = (sum(jobs), max(jobs))

    e = P["e2e4_crosscircuit"]
    train = select_circuits(e["train"])
    evals = select_circuits(e["eval"], max_and=e["eval_max_and"])
    t_train = np.mean([t_eval(c) for c in train])
    n_jobs = len(e["agents"]) * len(e["seeds"]) * (len(e["state_modes"])
                                                  + len(e.get("variants") or {}) * len(e.get("variant_modes", ["full"])))
    one = e["episodes"] * (t_train + RL_OVERHEAD) + sum(t_eval(c) for c in evals)
    est["E2/E4"] = (n_jobs * one, one)

    e = P["e3_percircuit"]
    cs = select_circuits(e["circuits"], max_and=e["max_and"])
    jobs = []
    for c in cs:
        for m in e["methods"]:
            extra = RL_OVERHEAD if m not in ("random_search", "mcts") else 0.0
            jobs += [e["episodes"] * (t_eval(c) + extra)] * len(e["seeds"])
    est["E3"] = (sum(jobs), max(jobs))

    e = P["e5_openloop"]
    cs = select_circuits(e["circuits"], max_and=e["max_and"])
    tc = {c["name"]: t_eval(c) for c in cs}
    pc = [e["per_circuit_budget"] * tc[c["name"]] for c in cs for _ in e["seeds"]]
    common = [e["common_budget"] * sum(tc.values())] * len(e["seeds"])
    loo = [e["loo_budget"] * (sum(tc.values()) - tc[c["name"]]) for c in cs for _ in e["loo_seeds"]]
    est["E5"] = (sum(pc) + sum(common) + sum(loo), max(pc + common + loo))

    e = P["e6_budget"]
    cs = select_circuits(e["circuits"], max_and=e["max_and"])
    jobs = [b * t_eval(c) for c in cs for b in e["budgets"] for _ in e["methods"] for _ in e["seeds"]]
    est["E6"] = (sum(jobs), max(jobs))

    print(f"\nEstimated wall clock with {args.workers} workers (+-50 %):")
    total = 0.0
    for k, (cpu, longest) in est.items():
        wall = max(cpu / args.workers, longest) * 1.15     # 15 % for process start-up, I/O, imbalance
        total += wall
        print(f"  {k:6s} {wall / 3600:6.2f} h   (longest single job {longest / 3600:.2f} h)")
    print(f"  {'TOTAL':6s} {total / 3600:6.2f} h")


if __name__ == "__main__":
    main()
