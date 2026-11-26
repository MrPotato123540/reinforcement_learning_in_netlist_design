# SPDX-License-Identifier: MIT
"""Value-based agents (written from the original papers; no third-party agent code is included).

=================  =====================================================================
name               reference
=================  =====================================================================
``dqn``            Mnih et al., Nature 2015
``double_dqn``     van Hasselt, Guez, Silver, AAAI 2016
``dueling_ddqn``   Wang et al., ICML 2016 (dueling head) + Double DQN target
``ddql``           Nagarajan, White, Machado, "Deep Double Q-learning", NeurIPS 2026
=================  =====================================================================
"""
from .ddql import DDQLAgent
from .dqn import DQNAgent, DQNConfig

AGENTS = ("dqn", "double_dqn", "dueling_ddqn", "ddql")


def make_agent(name: str, obs_dim: int, n_actions: int, cfg: DQNConfig | None = None, seed: int = 0):
    cfg = cfg or DQNConfig()
    if name == "dqn":
        return DQNAgent(obs_dim, n_actions, cfg, double=False, dueling=False, seed=seed)
    if name == "double_dqn":
        return DQNAgent(obs_dim, n_actions, cfg, double=True, dueling=False, seed=seed)
    if name == "dueling_ddqn":
        return DQNAgent(obs_dim, n_actions, cfg, double=True, dueling=True, seed=seed)
    if name == "ddql":
        return DDQLAgent(obs_dim, n_actions, cfg, seed=seed)
    raise ValueError(f"unknown agent {name!r}; choose from {AGENTS}")


__all__ = ["AGENTS", "DDQLAgent", "DQNAgent", "DQNConfig", "make_agent"]
