# SPDX-License-Identifier: MIT
"""E5 - The open-loop gap: an upper-bound estimate of what observing the state can be worth.

ABC transformations are deterministic and every episode starts from the same AIG, so for a single
circuit the best closed-loop policy is no better than the best fixed (open-loop) recipe. Across a
SET of circuits the best a state-aware policy can do is to play each circuit's own best recipe,
while a state-blind policy must play one common recipe. Hence

    value of state  <=  mean_c [ impr(best recipe of c) ] - impr(best common recipe)   (open-loop gap)

Both optima are estimated with the same UCT search (lsrl.search), so the gap is itself an estimate.
A leave-one-out (LOO) variant measures how well a common recipe found on the other circuits
transfers to an unseen one (the open-loop counterpart of E4).

Jobs: "pc"  : UCT per circuit and seed            -> estimate of each circuit's optimum
      "common": UCT for one recipe on all circuits  -> estimate of the best common recipe
      "loo" : UCT for one recipe on all-but-one     -> its quality on the held-out circuit
"""
from __future__ import annotations

import numpy as np

from common import ROOT, load_config, parse_args, run_jobs

from lsrl.abc_backend import RESYN2, make_backend
from lsrl.search import C_UCT, circuit_objective, uct_search
from lsrl.utils import select_circuits, set_global_seed


def _evaluate_all(backend, circuits: list[dict], recipe) -> dict:
    out = {}
    for c in circuits:
        s = backend.evaluate(c["abs_path"], recipe)
        out[c["name"]] = {"and": s.num_and, "levels": s.levels}
    return out


def worker(job: dict) -> list[dict]:
    set_global_seed(job["seed"])
    backend = make_backend("abc_py")
    rng = np.random.default_rng(job["seed"] + 1000 * job.get("fold", 0))
    circuits, L = job["circuits"], job["horizon"]
    ref = {c["name"]: {"init_and": backend.evaluate(c["abs_path"], []).num_and,
                       "resyn2_and": backend.evaluate(c["abs_path"], RESYN2).num_and} for c in circuits}
    base = {"exp": "e5", "kind": job["kind"], "seed": job["seed"], "reference": ref}

    if job["kind"] == "pc":
        c = next(x for x in circuits if x["name"] == job["target"])
        value, _ = circuit_objective(backend, c["abs_path"])
        res = uct_search(value, L, job["budget"], rng, c=C_UCT)
        return [{**base, "circuit_name": c["name"], "recipe": res["recipe"], "evals": res["evals"],
                 "results": _evaluate_all(backend, [c], res["recipe"])}]

    train = [c for c in circuits if c["name"] != job.get("target")]
    objs = [circuit_objective(backend, c["abs_path"])[0] for c in train]

    def joint(seq):  # mean normalised gain over the training circuits
        return float(np.mean([f(seq) for f in objs]))

    res = uct_search(joint, L, job["budget"], rng, c=C_UCT)
    rec = {**base, "recipe": res["recipe"], "evals": res["evals"], "train": [c["name"] for c in train],
           "results": _evaluate_all(backend, circuits, res["recipe"])}
    if job["kind"] == "loo":
        rec["circuit_name"] = job["target"]
    return [rec]


def main() -> None:
    args = parse_args(__doc__)
    common, cfg = load_config(args.config, "e5_openloop", args.profile)
    out = (args.out or ROOT / "results" / "e5") / "runs.jsonl"
    circuits = [{"name": c["name"], "abs_path": c["abs_path"], "num_and": c["num_and"]}
                for c in select_circuits(cfg["circuits"], max_and=cfg["max_and"])]
    info = {"circuits": circuits, "horizon": common["horizon"]}
    jobs = []
    for s in cfg["seeds"]:
        jobs.append({**info, "kind": "common", "seed": s, "budget": cfg["common_budget"]})
        for c in circuits:
            jobs.append({**info, "kind": "pc", "seed": s, "target": c["name"],
                         "budget": cfg["per_circuit_budget"]})
    for s in cfg["loo_seeds"]:
        for i, c in enumerate(circuits):
            jobs.append({**info, "kind": "loo", "seed": s, "target": c["name"], "fold": i + 1,
                         "budget": cfg["loo_budget"]})
    run_jobs(jobs, worker, out, args.workers, args.resume,
             key=lambda r: (r["kind"], r.get("circuit_name", r.get("target", "")), r["seed"]))


if __name__ == "__main__":
    main()
