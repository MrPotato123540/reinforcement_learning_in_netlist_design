# SPDX-License-Identifier: MIT
"""Agents are tested on a tiny ABC-free MDP whose optimal policy is known."""
import gymnasium as gym
import numpy as np
import pytest
import torch

from lsrl.agents import AGENTS, DQNConfig, make_agent
from lsrl.agents.networks import DuelingQNetwork
from lsrl.train import train_value_agent


class ChainEnv(gym.Env):
    """3 steps; at step t the rewarding action is (t + 2) % 7. State = one-hot time index."""

    def __init__(self, horizon: int = 3):
        self.horizon = horizon
        self.observation_space = gym.spaces.Box(0, 1, (horizon + 1,), np.float32)
        self.action_space = gym.spaces.Discrete(7)

    def _obs(self):
        o = np.zeros(self.horizon + 1, np.float32)
        o[self.t] = 1
        return o

    def reset(self, *, seed=None, options=None):
        self.t, self.actions = 0, []
        return self._obs(), self._info()

    def step(self, a):
        r = 1.0 if a == (self.t + 2) % 7 else 0.0
        self.actions.append(int(a))
        self.t += 1
        return self._obs(), r, self.t >= self.horizon, False, self._info()

    def _info(self):
        return {"circuit": "chain", "num_and": -sum(1 for i, a in enumerate(self.actions)
                                                    if a == (i + 2) % 7),
                "levels": 0, "recipe": list(self.actions), "resyn2_and": 1, "init_and": 1}


@pytest.mark.parametrize("name", AGENTS)
def test_agent_learns_optimal_chain_policy(name):
    env = ChainEnv()
    cfg = DQNConfig(hidden=(32,), learning_starts=50, batch_size=32, target_update=50, lr=3e-3,
                    buffer_size=5000)
    agent = make_agent(name, env.observation_space.shape[0], 7, cfg, seed=0)
    train_value_agent(env, agent, episodes=400)
    obs, _ = env.reset()
    for t in range(env.horizon):
        assert agent.act(obs, explore=False) == (t + 2) % 7
        obs, *_ = env.step(agent.act(obs, explore=False))


def test_dueling_head_is_identifiable():
    net = DuelingQNetwork(5, 7, (16, 16))
    x = torch.randn(4, 5)
    q = net(x)
    z = net.trunk(x)
    adv = net.adv(z)
    # Q - V must equal the mean-subtracted advantage, so mean_a (Q - V) = 0
    assert torch.allclose((q - net.value(z)).mean(dim=1), torch.zeros(4), atol=1e-6)
    assert q.shape == (4, 7) and adv.shape == (4, 7)


def test_epsilon_schedule():
    cfg = DQNConfig(total_steps=1000, eps_fraction=0.5, eps_start=1.0, eps_end=0.1)
    agent = make_agent("dqn", 4, 7, cfg)
    assert agent.epsilon == pytest.approx(1.0)
    agent.steps = 250
    assert agent.epsilon == pytest.approx(0.55)
    agent.steps = 5000
    assert agent.epsilon == pytest.approx(0.1)


def test_regularised_agent_acts_deterministically():
    """With dropout the greedy action must not depend on dropout noise (acting uses eval mode)."""
    import numpy as np
    from lsrl.agents import DQNConfig, make_agent
    cfg = DQNConfig(hidden=(32, 32), dropout=0.5, weight_decay=0.01, learning_starts=1, batch_size=4)
    for name in ("double_dqn", "ddql", "dueling_ddqn"):
        agent = make_agent(name, 5, 3, cfg, seed=0)
        obs = np.ones(5, dtype=np.float32)
        assert len({agent.act(obs, explore=False) for _ in range(20)}) == 1
        for _ in range(8):                      # a few updates must run with dropout + AdamW
            agent.observe(obs, 0, 1.0, obs, False)
