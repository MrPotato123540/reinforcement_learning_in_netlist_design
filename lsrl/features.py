# SPDX-License-Identifier: MIT
"""State representations for the logic-synthesis MDP.

The representation is the independent variable of the state-ablation experiment (E2), so every
mode is defined here in one place:

``full``    time index + dynamic AIG statistics + structural statistics + action history +
            static circuit descriptors (this work).
``time``    only the time index (one-hot). A policy that sees only the time step can represent
            exactly one fixed recipe, i.e. an open-loop "common sequence" (Rethinking, 2022).
``random``  i.i.d. Gaussian noise of the same dimension as ``full``; the non-informative control
            used by Rethinking (2022).
``drills``  DRiLLS-style statistics (#PI, #PO, #nodes, #edges, #levels, #latches, %AND, %NOT),
            re-implemented from the feature list given in DRiLLS/Rethinking. As in the original
            there is no time index and no action history.

Everything is computed from :class:`~lsrl.abc_backend.AigStats` plus ``graph_stats()``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .abc_backend import N_ACTIONS, AigStats

STATE_MODES = ("full", "time", "random", "drills")


@dataclass
class EpisodeTrace:
    """Everything the feature extractor may look at during one episode."""
    horizon: int
    s0: AigStats
    g0: tuple[float, float, float]
    t: int = 0
    cur: AigStats | None = None
    prev: AigStats | None = None
    g: tuple[float, float, float] = (0.0, 0.0, 0.0)
    best_and: int = 0
    actions: list[int] = field(default_factory=list)


def _onehot(i: int, n: int) -> np.ndarray:
    v = np.zeros(n, dtype=np.float32)
    if 0 <= i < n:
        v[i] = 1.0
    return v


class FeatureExtractor:
    """Maps an :class:`EpisodeTrace` to a fixed-size float32 vector."""

    def __init__(self, mode: str, horizon: int, rng: np.random.Generator | None = None) -> None:
        if mode not in STATE_MODES:
            raise ValueError(f"state_mode must be one of {STATE_MODES}, got {mode!r}")
        self.mode, self.horizon = mode, horizon
        self.rng = rng or np.random.default_rng()
        self._full_dim = len(self._full(self._dummy_trace()))
        self.dim = {"full": self._full_dim, "time": horizon + 1, "random": self._full_dim,
                    "drills": 8}[mode]

    # ------------------------------------------------------------------------------------- modes
    def __call__(self, tr: EpisodeTrace) -> np.ndarray:
        if self.mode == "full":
            return self._full(tr)
        if self.mode == "time":
            return _onehot(tr.t, self.horizon + 1)
        if self.mode == "random":
            return self.rng.standard_normal(self._full_dim).astype(np.float32)
        return self._drills(tr)

    def _full(self, tr: EpisodeTrace) -> np.ndarray:
        s0, cur, prev = tr.s0, tr.cur, tr.prev or tr.cur
        a0, l0 = max(s0.num_and, 1), max(s0.levels, 1)
        last = tr.actions[-1] if tr.actions else -1
        counts = np.bincount(tr.actions, minlength=N_ACTIONS).astype(np.float32) / tr.horizon
        dyn = np.array([
            cur.num_and / a0,                      # remaining area (relative)
            cur.levels / l0,                       # remaining depth (relative)
            (prev.num_and - cur.num_and) / a0,     # area gain of the last action
            (prev.levels - cur.levels) / l0,       # depth gain of the last action
            tr.best_and / a0,                      # best area seen in this episode
        ], dtype=np.float32)
        structure = np.array([
            tr.g[0] / 4.0, tr.g[1], tr.g[2],               # current fan-out / sharing / inversion
            tr.g[0] / 4.0 - tr.g0[0] / 4.0, tr.g[1] - tr.g0[1], tr.g[2] - tr.g0[2],  # change vs. s0
        ], dtype=np.float32)
        static = np.array([                         # circuit descriptors (constant in an episode)
            math.log10(a0) / 5.0,
            math.log10(l0 + 1) / 4.0,
            s0.num_in / max(s0.num_in + s0.num_out, 1),
            math.log10(s0.num_in + s0.num_out + 1) / 4.0,
        ], dtype=np.float32)
        return np.concatenate([_onehot(tr.t, tr.horizon + 1), dyn, structure,
                               _onehot(last, N_ACTIONS), counts, static])

    def _drills(self, tr: EpisodeTrace) -> np.ndarray:
        s0, cur = tr.s0, tr.cur
        a0, l0 = max(s0.num_and, 1), max(s0.levels, 1)
        return np.array([
            math.log10(cur.num_in + 1) / 4.0,      # #primary inputs
            math.log10(cur.num_out + 1) / 4.0,     # #primary outputs
            cur.num_and / a0,                      # #nodes   (normalised by the initial AIG)
            (2 * cur.num_and) / (2 * a0),          # #edges   (2 fan-ins per AND node)
            cur.levels / l0,                       # #levels
            0.0,                                   # #latches (always 0 after 'comb')
            1.0,                                   # %AND     (an AIG contains only AND nodes)
            tr.g[2],                               # %NOT     (inverted fan-in edges)
        ], dtype=np.float32)

    # -------------------------------------------------------------------------------------- misc
    def _dummy_trace(self) -> EpisodeTrace:
        s = AigStats(100, 10, 10, 10)
        return EpisodeTrace(horizon=self.horizon, s0=s, g0=(1.0, 0.3, 0.4), cur=s, prev=s,
                            g=(1.0, 0.3, 0.4), best_and=100)
