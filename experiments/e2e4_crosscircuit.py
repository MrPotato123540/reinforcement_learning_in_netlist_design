# SPDX-License-Identifier: MIT
"""E2 + E4 - Cross-circuit policies: does the state representation matter, and do they transfer?

One policy is trained on the EPFL training circuits (a new circuit is drawn every episode) with each
state representation of :mod:`lsrl.features`:

  full   - this work            time   - open-loop common sequence (Rethinking's conclusion)
  random - Rethinking's control drills - DRiLLS-style statistics

The trained policy is then rolled out greedily (one recipe evaluation, no further search) on
  * the training circuits         (E2, in-sample),
  * held-out EPFL circuits        (E2, generalisation),
  * BLogic MCU modules            (E4, transfer to a real RISC-V SoC never seen in training).

Optional regularisation variants (config ``variants``, applied to the modes in ``variant_modes``)
re-train the same agent with e.g. weight decay and dropout, to test whether the drop of ``full`` on
unseen circuits is over-fitting that standard regularisation removes. Their values are fixed a priori
(library defaults), never tuned on BLogic.

If the state carries useful information, ``full`` must beat ``time`` (which can only express one
fixed recipe) on circuits whose best recipes differ. If Rethinking is right, all modes tie.
"""
from __future__ import annotations

import numpy as np

from common import ROOT, agent_config, load_config, parse_args, run_jobs

from lsrl.abc_backend import make_backend
from lsrl.agents import make_agent
from lsrl.env import LogicSynthEnv
from lsrl.train import greedy_rollout, train_value_agent
from lsrl.utils import select_circuits, set_global_seed


def worker(job: dict) -> list[dict]:
    set_global_seed(job["seed"])
    backend = make_backend("abc_py")
    env = LogicSynthEnv(job["train_paths"], horizon=job["horizon"], state_mode=job["state_mode"],
                        backend=backend, seed=job["seed"])
    cfg = agent_config({"agent": {**job["agent"], **job.get("overrides", {})}})
    agent = make_agent(job["agent_name"], env.observation_space.shape[0], env.action_space.n, cfg,
                       seed=job["seed"])
    tr = train_value_agent(env, agent, job["episodes"])
    records = []
    for e in job["eval"]:
        env.features.rng = np.random.default_rng(job["seed"] + 104729)  # 'random' mode at test time
        res = greedy_rollout(env, lambda o: agent.act(o, explore=False), e["path"])
        records.append({
            "exp": "e2e4", "agent": job["agent_name"], "state_mode": job["state_mode"],
            "variant": job.get("variant", "base"), "overrides": job.get("overrides", {}),
            "seed": job["seed"], "episodes": job["episodes"], "circuit_name": e["name"],
            "set": e["set"], "in_training_set": e["path"] in job["train_paths"],
            "init_and": res["init_and"], "resyn2_and": res["resyn2_and"],
            "policy_and": res["num_and"], "policy_levels": res["levels"],
            "policy_recipe": res["recipe"], "train_seconds": tr["train_seconds"],
            "train_last100_mean_and_ratio": float(sum(h["num_and"] / h["resyn2_and"]
                                                      for h in tr["history"][-100:]) / 100),
        })
    return records


def main() -> None:
    args = parse_args(__doc__)
    common, cfg = load_config(args.config, "e2e4_crosscircuit", args.profile)
    out = (args.out or ROOT / "results" / "e2e4") / "eval.jsonl"
    train = select_circuits(cfg["train"])
    evals = select_circuits(cfg["eval"], max_and=cfg["eval_max_and"])
    variants = [("base", {}, cfg["state_modes"])]
    for name, overrides in (cfg.get("variants") or {}).items():
        variants.append((name, overrides, cfg.get("variant_modes", ["full"])))
    jobs = []
    for variant, overrides, modes in variants:      # base runs first, regularised variants last
        for agent in cfg["agents"]:
            for mode in modes:
                for s in cfg["seeds"]:
                    jobs.append({"agent_name": agent, "state_mode": mode, "seed": s,
                                 "variant": variant, "overrides": overrides,
                                 "episodes": cfg["episodes"], "horizon": common["horizon"],
                                 "agent": common["agent"],
                                 "train_paths": [c["abs_path"] for c in train],
                                 "eval": [{"name": c["name"], "set": c["set"], "path": c["abs_path"]}
                                          for c in evals]})
    run_jobs(jobs, worker, out, args.workers, args.resume,
             key=lambda r: (r.get("agent_name", r.get("agent")), r["state_mode"], r["seed"],
                            r.get("variant", "base")))


if __name__ == "__main__":
    main()
