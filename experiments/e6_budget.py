# SPDX-License-Identifier: MIT
"""E6 - Budget curve for the search baselines of E3.

E3 compares every method at one equal budget of recipe evaluations. A tree search such as MCTS may
simply need more evaluations to pay off (AlphaSyn uses far larger budgets), so here random search
and MCTS (UCT) are re-run on the same circuits with larger budgets. The analysis compares them with
the RL agents of E3 at the E3 budget and answers: how many evaluations does each baseline need to
reach what the RL agents find with the E3 budget?
"""
from __future__ import annotations

from common import ROOT, load_config, parse_args, run_jobs
from e3_percircuit import worker

from lsrl.utils import select_circuits


def main() -> None:
    args = parse_args(__doc__)
    common, cfg = load_config(args.config, "e6_budget", args.profile)
    out = (args.out or ROOT / "results" / "e6") / "runs.jsonl"
    circuits = select_circuits(cfg["circuits"], max_and=cfg["max_and"])
    jobs = []
    for c in circuits:
        info = {"name": c["name"], "set": c["set"], "path": c["abs_path"], "init_and": c["num_and"],
                "horizon": common["horizon"], "state_mode": "full", "agent": common["agent"]}
        for b in cfg["budgets"]:
            for m in cfg["methods"]:
                for s in cfg["seeds"]:
                    jobs.append({**info, "method": m, "seed": s, "episodes": b})
    jobs.sort(key=lambda j: (-j["episodes"], -j["init_and"]))   # longest jobs first
    run_jobs(jobs, worker, out, args.workers, args.resume,
             key=lambda r: (r.get("circuit_name", r.get("name")), r["method"], r["seed"], r["episodes"]))


if __name__ == "__main__":
    main()
