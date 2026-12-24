# SPDX-License-Identifier: MIT
"""Deep Double Q-learning (DDQL), following Nagarajan, White & Machado (NeurIPS 2026).

Double DQN decouples action selection and evaluation only loosely: it trains a single Q-function and
evaluates with a lagged copy of it. DDQL trains two Q-functions Q_A and Q_B that bootstrap off each
other, as in tabular Double Q-learning (van Hasselt, 2010):

    y_A = r + g (1-d) Q_B^tgt(s', argmax_a Q_A(s', a))
    y_B = r + g (1-d) Q_A^tgt(s', argmax_a Q_B(s', a))

Both networks are updated at every gradient step on independently sampled minibatches, each with its
own target network. Actions are greedy w.r.t. the average (Q_A + Q_B) / 2.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .dqn import DQNConfig
from .networks import QNetwork, eval_forward, make_optimizer
from .replay import ReplayBuffer


class DDQLAgent:
    double = True
    dueling = False

    def __init__(self, obs_dim: int, n_actions: int, cfg: DQNConfig, seed: int = 0) -> None:
        self.cfg, self.n_actions = cfg, n_actions
        self.rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        self.device = torch.device(cfg.device)
        self.q = [QNetwork(obs_dim, n_actions, cfg.hidden, cfg.dropout).to(self.device) for _ in range(2)]
        self.q_tgt = [QNetwork(obs_dim, n_actions, cfg.hidden, cfg.dropout).to(self.device) for _ in range(2)]
        for net, tgt in zip(self.q, self.q_tgt):
            tgt.load_state_dict(net.state_dict())
            tgt.requires_grad_(False)
            tgt.eval()
        self.opt = [make_optimizer(net.parameters(), cfg.lr, cfg.weight_decay) for net in self.q]
        self.buffer = ReplayBuffer(cfg.buffer_size, obs_dim, self.rng)
        self.steps = self.updates = 0
        self.last_loss = float("nan")

    @property
    def epsilon(self) -> float:
        c = self.cfg
        frac = min(1.0, self.steps / max(1.0, c.eps_fraction * c.total_steps))
        return c.eps_start + frac * (c.eps_end - c.eps_start)

    @torch.no_grad()
    def q_values(self, obs: np.ndarray) -> np.ndarray:
        x = torch.as_tensor(np.asarray(obs, dtype=np.float32), device=self.device)
        x = x.unsqueeze(0) if x.ndim == 1 else x
        return (0.5 * (eval_forward(self.q[0], x) + eval_forward(self.q[1], x))).cpu().numpy()

    def act(self, obs: np.ndarray, explore: bool = True) -> int:
        if explore and self.rng.random() < self.epsilon:
            return int(self.rng.integers(self.n_actions))
        return int(np.argmax(self.q_values(obs)[0]))

    def observe(self, obs, action, reward, next_obs, done) -> None:
        self.buffer.add(obs, action, reward, next_obs, done)
        self.steps += 1
        c = self.cfg
        if self.steps >= c.learning_starts and self.steps % c.train_freq == 0 \
                and len(self.buffer) >= c.batch_size:
            self.last_loss = self.update()

    def _update_one(self, i: int) -> float:
        j = 1 - i
        s, a, r, s2, d = (torch.as_tensor(x, device=self.device) for x in
                          self.buffer.sample(self.cfg.batch_size))
        with torch.no_grad():
            a_star = eval_forward(self.q[i], s2).argmax(dim=1, keepdim=True)  # select with Q_i
            q_next = self.q_tgt[j](s2).gather(1, a_star).squeeze(1)      # evaluate with Q_j
            y = r + self.cfg.gamma * (1.0 - d) * q_next
        q = self.q[i](s).gather(1, a.unsqueeze(1)).squeeze(1)
        loss = F.smooth_l1_loss(q, y)
        self.opt[i].zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.q[i].parameters(), self.cfg.grad_clip)
        self.opt[i].step()
        return float(loss.item())

    def update(self) -> float:
        loss = 0.5 * (self._update_one(0) + self._update_one(1))
        self.updates += 1
        if self.updates % self.cfg.target_update == 0:
            for net, tgt in zip(self.q, self.q_tgt):
                tgt.load_state_dict(net.state_dict())
        return loss

    def save(self, path: str | Path) -> None:
        torch.save({"q0": self.q[0].state_dict(), "q1": self.q[1].state_dict(),
                    "cfg": self.cfg.to_dict()}, path)

    def load(self, path: str | Path) -> None:
        ckpt = torch.load(path, map_location=self.device, weights_only=False)
        for k, net, tgt in zip(("q0", "q1"), self.q, self.q_tgt):
            net.load_state_dict(ckpt[k])
            tgt.load_state_dict(ckpt[k])
