# SPDX-License-Identifier: MIT
"""Training and evaluation loops shared by all experiments."""
from __future__ import annotations

import time
from typing import Callable

import numpy as np

from .env import LogicSynthEnv


def run_episode(env: LogicSynthEnv, agent=None, explore: bool = True, learn: bool = True,
                policy: Callable[[np.ndarray], int] | None = None, options: dict | None = None) -> dict:
    """Play one episode with ``agent`` (or a plain ``policy`` callable)."""
    obs, info = env.reset(options=options)
    ret, done = 0.0, False
    while not done:
        a = policy(obs) if policy is not None else agent.act(obs, explore=explore)
        obs2, r, term, trunc, info = env.step(a)
        done = term or trunc
        if learn and agent is not None:
            agent.observe(obs, a, r, obs2, term)
        obs, ret = obs2, ret + r
    return {"circuit": info["circuit"], "num_and": info["num_and"], "levels": info["levels"],
            "recipe": info["recipe"], "return": ret, "resyn2_and": info["resyn2_and"],
            "init_and": info["init_and"]}


def train_value_agent(env: LogicSynthEnv, agent, episodes: int, log_every: int = 0) -> dict:
    """Train a DQN-family agent for ``episodes`` recipe evaluations.

    Returns the per-episode history and, per circuit, the best recipe found during training
    (the "search" result used when RL is employed as a per-circuit optimiser).
    """
    agent.cfg.total_steps = episodes * env.horizon
    history, best = [], {}
    t0 = time.time()
    for ep in range(episodes):
        res = run_episode(env, agent, explore=True, learn=True)
        res.update({"episode": ep, "epsilon": agent.epsilon, "loss": agent.last_loss})
        history.append(res)
        b = best.get(res["circuit"])
        if b is None or (res["num_and"], res["levels"]) < (b["num_and"], b["levels"]):
            best[res["circuit"]] = {"num_and": res["num_and"], "levels": res["levels"],
                                    "recipe": res["recipe"], "episode": ep}
        if log_every and (ep + 1) % log_every == 0:
            recent = history[-log_every:]
            print(f"    ep {ep + 1:5d}  eps={agent.epsilon:.2f}  "
                  f"mean_and={np.mean([h['num_and'] for h in recent]):9.1f}  "
                  f"loss={agent.last_loss:.4f}", flush=True)
    return {"history": history, "best": best, "train_seconds": time.time() - t0}


def greedy_rollout(env: LogicSynthEnv, act: Callable[[np.ndarray], int], circuit: str) -> dict:
    """Deterministic rollout of a trained policy on one circuit (one recipe evaluation)."""
    return run_episode(env, policy=act, explore=False, learn=False, options={"circuit": circuit})


def best_so_far_curve(history: list[dict], circuit: str | None = None) -> list[int]:
    curve, best = [], None
    for h in history:
        if circuit is None or h["circuit"] == circuit:
            best = h["num_and"] if best is None else min(best, h["num_and"])
            curve.append(best)
    return curve


# ----------------------------------------------------------------------------------------- PPO
def train_ppo(env: LogicSynthEnv, episodes: int, seed: int, hidden=(128, 128), n_steps: int = 200,
              lr: float = 3e-4) -> dict:
    """PPO (Schulman et al., 2017) from Stable-Baselines3 on the same environment and budget."""
    from stable_baselines3 import PPO
    from stable_baselines3.common.callbacks import BaseCallback

    history, best = [], {}

    class _Recorder(BaseCallback):
        def _on_step(self) -> bool:
            for info, done in zip(self.locals["infos"], self.locals["dones"]):
                if done:
                    rec = {"circuit": info["circuit"], "num_and": info["num_and"],
                           "levels": info["levels"], "recipe": info["recipe"],
                           "resyn2_and": info["resyn2_and"], "init_and": info["init_and"],
                           "episode": len(history)}
                    history.append(rec)
                    b = best.get(rec["circuit"])
                    if b is None or (rec["num_and"], rec["levels"]) < (b["num_and"], b["levels"]):
                        best[rec["circuit"]] = {"num_and": rec["num_and"], "levels": rec["levels"],
                                                "recipe": rec["recipe"], "episode": rec["episode"]}
            return True

    t0 = time.time()
    model = PPO("MlpPolicy", env, n_steps=n_steps, batch_size=50, learning_rate=lr, gamma=0.99,
                seed=seed, verbose=0, device="cpu",
                policy_kwargs={"net_arch": list(hidden)})
    model.learn(total_timesteps=episodes * env.horizon, callback=_Recorder())

    def act(obs: np.ndarray) -> int:
        return int(model.predict(obs, deterministic=True)[0])

    return {"history": history, "best": best, "train_seconds": time.time() - t0, "model": model,
            "act": act}
