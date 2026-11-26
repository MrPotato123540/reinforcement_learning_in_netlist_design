# SPDX-License-Identifier: MIT
"""E3 - RL as a per-circuit optimiser, compared at an equal budget of recipe evaluations.

For every circuit and seed each method gets ``episodes`` recipe evaluations:
  * DQN, Double DQN, Dueling Double DQN, DDQL, PPO : one training episode = one evaluation;
    reported: best recipe found during training ("search") and the final greedy policy ("policy").
  * random search                                 : ``episodes`` uniformly random recipes.
  * MCTS (UCT, max backup)                        : ``episodes`` distinct recipe evaluations.
resyn2 and greedy (myopic) search are deterministic and computed once per circuit.

Note: with a fixed start AIG and deterministic ABC transformations the per-circuit MDP always has
an optimal *open-loop* recipe; this experiment therefore measures search efficiency, not whether the
state is used (that is E2).
"""
from __future__ import annotations

import numpy as np

from common import ROOT, agent_config, load_config, parse_args, run_jobs

from lsrl.abc_backend import make_backend
from lsrl.agents import AGENTS, make_agent
from lsrl.baselines import greedy, random_search, resyn2
from lsrl.env import LogicSynthEnv
from lsrl.search import mcts
from lsrl.train import best_so_far_curve, greedy_rollout, train_ppo, train_value_agent
from lsrl.utils import select_circuits, set_global_seed


def worker(job: dict) -> list[dict]:
    set_global_seed(job["seed"])
    backend = make_backend("abc_py")
    c, L, E, m = job["path"], job["horizon"], job["episodes"], job["method"]
    base = {"exp": "e3", "circuit_name": job["name"], "set": job["set"], "method": m,
            "seed": job["seed"], "episodes": E, "init_and": job["init_and"]}
    r2 = resyn2(backend, c)
    base.update({"resyn2_and": r2["num_and"], "resyn2_levels": r2["levels"]})

    if m in ("resyn2", "greedy"):
        res = r2 if m == "resyn2" else greedy(backend, c, L)
        return [{**base, "best_and": res["num_and"], "best_levels": res["levels"],
                 "best_recipe": res["recipe"], "policy_and": res["num_and"],
                 "policy_levels": res["levels"], "evals": res["evals"], "abc_calls": res["abc_calls"],
                 "curve": None, "train_seconds": 0.0}]
    if m in ("random_search", "mcts"):
        fn = random_search if m == "random_search" else mcts
        res = fn(backend, c, E, L, np.random.default_rng(job["seed"]))
        return [{**base, "best_and": res["num_and"], "best_levels": res["levels"],
                 "best_recipe": res["recipe"], "policy_and": None, "policy_levels": None,
                 "evals": E, "abc_calls": res["abc_calls"], "curve": res["curve"],
                 "train_seconds": 0.0}]

    env = LogicSynthEnv([c], horizon=L, state_mode=job["state_mode"], backend=backend,
                        seed=job["seed"])
    if m == "ppo":
        tr = train_ppo(env, E, seed=job["seed"], hidden=tuple(job["agent"]["hidden"]))
        act = tr["act"]
    elif m in AGENTS:
        cfg = agent_config({"agent": job["agent"]})
        agent = make_agent(m, env.observation_space.shape[0], env.action_space.n, cfg, seed=job["seed"])
        tr = train_value_agent(env, agent, E)
        def act(o):  # noqa: E306
            return agent.act(o, explore=False)
    else:
        raise ValueError(m)
    pol = greedy_rollout(env, act, c)
    best = tr["best"][c]
    return [{**base, "best_and": best["num_and"], "best_levels": best["levels"],
             "best_recipe": best["recipe"], "best_episode": best["episode"],
             "policy_and": pol["num_and"], "policy_levels": pol["levels"],
             "policy_recipe": pol["recipe"], "evals": E + 1, "abc_calls": backend.calls,
             "curve": best_so_far_curve(tr["history"]), "train_seconds": tr["train_seconds"]}]


def main() -> None:
    args = parse_args(__doc__)
    common, cfg = load_config(args.config, "e3_percircuit", args.profile)
    out = (args.out or ROOT / "results" / "e3") / "runs.jsonl"
    circuits = select_circuits(cfg["circuits"], max_and=cfg["max_and"])
    jobs = []
    for c in circuits:
        info = {"name": c["name"], "set": c["set"], "path": c["abs_path"], "init_and": c["num_and"],
                "horizon": common["horizon"], "episodes": cfg["episodes"],
                "state_mode": cfg["state_mode"], "agent": common["agent"]}
        for m in ("resyn2", "greedy"):
            jobs.append({**info, "method": m, "seed": 0})
        for m in cfg["methods"]:
            for s in cfg["seeds"]:
                jobs.append({**info, "method": m, "seed": s})
    jobs.sort(key=lambda j: -j["init_and"])
    run_jobs(jobs, worker, out, args.workers, args.resume,
             key=lambda r: (r.get("circuit_name", r.get("name")), r["method"], r["seed"]))


if __name__ == "__main__":
    main()
