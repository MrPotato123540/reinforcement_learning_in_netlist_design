# SPDX-License-Identifier: MIT
"""Q-networks: a plain MLP and a dueling MLP (Wang et al., 2016)."""
from __future__ import annotations

from typing import Sequence

import torch
from torch import nn


def mlp(in_dim: int, hidden: Sequence[int], out_dim: int | None, dropout: float = 0.0) -> nn.Sequential:
    """Linear-ReLU stack. ``dropout`` > 0 adds Dropout after every hidden ReLU (no extra parameters,
    so with dropout = 0 the network and its initialisation are exactly as before)."""
    layers: list[nn.Module] = []
    d = in_dim
    for h in hidden:
        layers += [nn.Linear(d, h), nn.ReLU()]
        if dropout > 0:
            layers.append(nn.Dropout(dropout))
        d = h
    if out_dim is not None:
        layers.append(nn.Linear(d, out_dim))
    return nn.Sequential(*layers)


class QNetwork(nn.Module):
    """Q(s, .) for all actions at once."""

    def __init__(self, obs_dim: int, n_actions: int, hidden: Sequence[int] = (128, 128),
                 dropout: float = 0.0) -> None:
        super().__init__()
        self.net = mlp(obs_dim, hidden, n_actions, dropout)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return self.net(obs)


class DuelingQNetwork(nn.Module):
    """Q(s,a) = V(s) + A(s,a) - mean_a' A(s,a')  (Wang et al., ICML 2016, Eq. 9)."""

    def __init__(self, obs_dim: int, n_actions: int, hidden: Sequence[int] = (128, 128),
                 dropout: float = 0.0) -> None:
        super().__init__()
        self.trunk = mlp(obs_dim, hidden[:-1], None, dropout) if len(hidden) > 1 else nn.Identity()
        d = hidden[-2] if len(hidden) > 1 else obs_dim
        self.value = nn.Sequential(nn.Linear(d, hidden[-1]), nn.ReLU(), nn.Linear(hidden[-1], 1))
        self.adv = nn.Sequential(nn.Linear(d, hidden[-1]), nn.ReLU(), nn.Linear(hidden[-1], n_actions))

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        z = self.trunk(obs)
        a = self.adv(z)
        return self.value(z) + a - a.mean(dim=-1, keepdim=True)


def eval_forward(net: nn.Module, x: torch.Tensor) -> torch.Tensor:
    """Forward pass with dropout switched off (acting and bootstrap targets), then restore mode."""
    was = net.training
    net.eval()
    try:
        return net(x)
    finally:
        net.train(was)


def make_optimizer(params, lr: float, weight_decay: float) -> torch.optim.Optimizer:
    """Adam as before; AdamW (decoupled weight decay, Loshchilov & Hutter 2019) if weight_decay > 0."""
    if weight_decay > 0:
        return torch.optim.AdamW(params, lr=lr, weight_decay=weight_decay)
    return torch.optim.Adam(params, lr=lr)
