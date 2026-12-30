# SPDX-License-Identifier: MIT
"""Second evaluation of the ``random`` state control, with fresh noise in every run.

In E2/E4 the noise generator was restarted from the same seed for every circuit, so a trained ``random``
agent saw the same inputs everywhere and applied one fixed sequence. Here the 20 agents (4 algorithms x
5 seeds) are trained again with the E2 settings and each circuit is run several times with new noise.
Policies that already exist in --policies are loaded instead of trained.

Usage: python experiments/random_control.py                 # evaluate the stored policies
       python experiments/random_control.py --policies new  # train from scratch into new/
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
from common import agent_config  # noqa: E402
from lsrl.abc_backend import make_backend  # noqa: E402
from lsrl.agents import make_agent  # noqa: E402
from lsrl.env import LogicSynthEnv  # noqa: E402
from lsrl.train import greedy_rollout, train_value_agent  # noqa: E402
from lsrl.utils import select_circuits, set_global_seed  # noqa: E402

AGENTS = ("dqn", "double_dqn", "dueling_ddqn", "ddql")


def nets(name, agent):
    """DDQL keeps two Q-networks; the other agents act with the online network."""
    return list(agent.q) if name == "ddql" else [agent.online]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", type=Path, default=ROOT / "results_full/report/random_policies")
    ap.add_argument("--out", type=Path, default=Path("random_fresh_noise.jsonl"))
    ap.add_argument("--backend", default="abc_py")
    ap.add_argument("--episodes", type=int, default=4000)
    ap.add_argument("--k-epfl", type=int, default=50, help="runs per EPFL circuit")
    ap.add_argument("--k-mcu", type=int, default=20, help="runs per MCU module")
    a = ap.parse_args()
    torch.set_num_threads(1)
    cfg = yaml.safe_load((ROOT / "configs/experiments.yaml").read_text())["common"]
    train = [c["abs_path"] for c in select_circuits(["epfl_train"])]
    test = [(c, a.k_epfl) for c in select_circuits(["epfl_train", "epfl_holdout"])]
    test += [(c, a.k_mcu) for c in select_circuits(["blogic"], max_and=12000)]
    backend = make_backend(a.backend)
    a.policies.mkdir(parents=True, exist_ok=True)
    with a.out.open("w") as f:
        for name in AGENTS:
            for seed in range(5):
                set_global_seed(seed)
                env = LogicSynthEnv(train, horizon=10, state_mode="random", backend=backend, seed=seed)
                agent = make_agent(name, env.observation_space.shape[0], env.action_space.n,
                                   agent_config({"agent": cfg["agent"]}), seed=seed)
                pt = a.policies / f"{name}_{seed}.pt"
                if pt.exists():
                    w = torch.load(pt, weights_only=True)
                    for net, state in zip(nets(name, agent), w if name == "ddql" else [w]):
                        net.load_state_dict(state)
                else:
                    train_value_agent(env, agent, a.episodes)
                    w = [q.state_dict() for q in nets(name, agent)]
                    torch.save(w if name == "ddql" else w[0], pt)
                for c, k in test:
                    env.features.rng = np.random.default_rng([seed, sum(map(ord, c["name"])), 2026])
                    runs = [greedy_rollout(env, lambda o: agent.act(o, explore=False), c["abs_path"]) for _ in range(k)]
                    f.write(json.dumps({"agent": name, "seed": seed, "circuit": c["name"], "set": c["set"],
                                        "resyn2_and": runs[0]["resyn2_and"],
                                        "policy_and": [r["num_and"] for r in runs]}) + "\n")
                f.flush()
                print(f"{name} seed {seed} done", flush=True)


if __name__ == "__main__":
    main()
