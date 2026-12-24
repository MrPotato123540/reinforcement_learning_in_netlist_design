# SPDX-License-Identifier: MIT
"""DQN, Double DQN and Dueling Double DQN in one class.

Targets (``d`` = 1 if s' is terminal):

    DQN         y = r + g (1-d) max_a' Q_tgt(s', a')                     (Mnih et al., 2015)
    Double DQN  y = r + g (1-d) Q_tgt(s', argmax_a' Q_online(s', a'))     (van Hasselt et al., 2016)

The dueling variant only changes the network head (Wang et al., 2016). Loss: Huber (smooth L1),
optimiser: Adam, hard target-network copy every ``target_update`` gradient steps.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .networks import DuelingQNetwork, QNetwork, eval_forward, make_optimizer
from .replay import ReplayBuffer


@dataclass
class DQNConfig:
    hidden: tuple[int, ...] = (128, 128)
    lr: float = 5e-4
    gamma: float = 0.99
    buffer_size: int = 20_000
    batch_size: int = 64
    learning_starts: int = 200        # environment steps before the first update
    train_freq: int = 1               # environment steps per gradient step
    target_update: int = 250          # gradient steps between hard target copies
    eps_start: float = 1.0
    eps_end: float = 0.05
    eps_fraction: float = 0.5         # fraction of total_steps over which epsilon decays linearly
    total_steps: int = 10_000         # set by the training loop (episodes x horizon)
    grad_clip: float = 10.0
    weight_decay: float = 0.0         # > 0: AdamW decoupled weight decay (regularisation ablation)
    dropout: float = 0.0              # > 0: dropout after hidden layers, training only
    device: str = "cpu"
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class DQNAgent:
    def __init__(self, obs_dim: int, n_actions: int, cfg: DQNConfig, double: bool = False,
                 dueling: bool = False, seed: int = 0) -> None:
        self.cfg, self.double, self.dueling, self.n_actions = cfg, double, dueling, n_actions
        self.rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        Net = DuelingQNetwork if dueling else QNetwork
        self.device = torch.device(cfg.device)
        self.online = Net(obs_dim, n_actions, cfg.hidden, cfg.dropout).to(self.device)
        self.target = Net(obs_dim, n_actions, cfg.hidden, cfg.dropout).to(self.device)
        self.target.load_state_dict(self.online.state_dict())
        self.target.requires_grad_(False)
        self.target.eval()
        self.opt = make_optimizer(self.online.parameters(), cfg.lr, cfg.weight_decay)
        self.buffer = ReplayBuffer(cfg.buffer_size, obs_dim, self.rng)
        self.steps = 0          # environment steps seen
        self.updates = 0        # gradient steps done
        self.last_loss = float("nan")

    # ------------------------------------------------------------------------------ acting
    @property
    def epsilon(self) -> float:
        c = self.cfg
        frac = min(1.0, self.steps / max(1.0, c.eps_fraction * c.total_steps))
        return c.eps_start + frac * (c.eps_end - c.eps_start)

    @torch.no_grad()
    def q_values(self, obs: np.ndarray) -> np.ndarray:
        x = torch.as_tensor(np.asarray(obs, dtype=np.float32), device=self.device)
        return eval_forward(self.online, x.unsqueeze(0) if x.ndim == 1 else x).cpu().numpy()

    def act(self, obs: np.ndarray, explore: bool = True) -> int:
        if explore and self.rng.random() < self.epsilon:
            return int(self.rng.integers(self.n_actions))
        return int(np.argmax(self.q_values(obs)[0]))

    # ----------------------------------------------------------------------------- learning
    def observe(self, obs, action, reward, next_obs, done) -> None:
        """Store a transition and run a gradient step when it is due."""
        self.buffer.add(obs, action, reward, next_obs, done)
        self.steps += 1
        c = self.cfg
        if self.steps >= c.learning_starts and self.steps % c.train_freq == 0 \
                and len(self.buffer) >= c.batch_size:
            self.last_loss = self.update()

    def _target(self, r, s2, d) -> torch.Tensor:
        with torch.no_grad():
            q_next_tgt = self.target(s2)
            if self.double:
                a_star = eval_forward(self.online, s2).argmax(dim=1, keepdim=True)
                q_next = q_next_tgt.gather(1, a_star).squeeze(1)
            else:
                q_next = q_next_tgt.max(dim=1).values
            return r + self.cfg.gamma * (1.0 - d) * q_next

    def update(self) -> float:
        s, a, r, s2, d = (torch.as_tensor(x, device=self.device) for x in
                          self.buffer.sample(self.cfg.batch_size))
        q = self.online(s).gather(1, a.unsqueeze(1)).squeeze(1)
        loss = F.smooth_l1_loss(q, self._target(r, s2, d))
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.online.parameters(), self.cfg.grad_clip)
        self.opt.step()
        self.updates += 1
        if self.updates % self.cfg.target_update == 0:
            self.target.load_state_dict(self.online.state_dict())
        return float(loss.item())

    # ---------------------------------------------------------------------------------- io
    def save(self, path: str | Path) -> None:
        torch.save({"online": self.online.state_dict(), "cfg": self.cfg.to_dict(),
                    "double": self.double, "dueling": self.dueling}, path)

    def load(self, path: str | Path) -> None:
        ckpt = torch.load(path, map_location=self.device, weights_only=False)
        self.online.load_state_dict(ckpt["online"])
        self.target.load_state_dict(ckpt["online"])
