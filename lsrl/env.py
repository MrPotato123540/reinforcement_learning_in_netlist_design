# SPDX-License-Identifier: MIT
"""Gymnasium environment: choose ``horizon`` ABC transformations to minimise the AIG node count.

MDP
---
* state   : ``FeatureExtractor(state_mode)`` of the current AIG and episode history
* action  : one of the 7 ABC transformations in :data:`lsrl.abc_backend.ACTIONS`
* reward  : AlphaSyn-style normalised area gain (Pei et al., ICCAD 2023, Eq. 3)

      r_t = sgn(A_{t-1} - A_t) * sqrt(|A_{t-1} - A_t| / b),   b = max(1, (A_0 - A_resyn2) / L)

  where ``A`` is the AND-node count and ``b`` is the mean per-step gain of ABC's resyn2 on the same
  circuit. The square root and ``b`` make rewards comparable across circuits of very different size.
  An optional depth term with weight ``level_weight`` uses the same form on the level count.
* episode : exactly ``horizon`` steps (``terminated`` at t = L; the time index is part of the state
  in ``full``/``time`` modes, so the process is Markov).

The environment works with several circuits: ``reset()`` draws one (uniformly or round-robin), or a
specific one can be requested with ``reset(options={"circuit": path})``.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence

import gymnasium as gym
import numpy as np

from .abc_backend import N_ACTIONS, RESYN2, AigStats, make_backend
from .features import EpisodeTrace, FeatureExtractor


def _signed_sqrt(delta: float, base: float) -> float:
    return math.copysign(math.sqrt(abs(delta) / base), delta) if delta else 0.0


class LogicSynthEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(
        self,
        circuits: Sequence[str | Path],
        horizon: int = 10,
        state_mode: str = "full",
        level_weight: float = 0.0,
        sampling: str = "random",
        backend: Any = None,
        seed: int | None = None,
    ) -> None:
        super().__init__()
        if not circuits:
            raise ValueError("at least one circuit is required")
        self.circuits = [str(Path(c)) for c in circuits]
        self.horizon, self.level_weight, self.sampling = horizon, level_weight, sampling
        self.backend = backend or make_backend("abc_py")
        self._rng = np.random.default_rng(seed)
        self.features = FeatureExtractor(state_mode, horizon, rng=np.random.default_rng(
            None if seed is None else seed + 7919))
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (self.features.dim,), np.float32)
        self.action_space = gym.spaces.Discrete(N_ACTIONS)
        self._ref: dict[str, dict] = {}   # per-circuit cache: initial stats, graph stats, resyn2
        self._cycle = 0
        self.trace: EpisodeTrace | None = None
        self.circuit: str | None = None
        self.episodes = 0                 # = number of complete recipe evaluations (budget unit)

    # -------------------------------------------------------------------------------- reference
    def reference(self, circuit: str) -> dict:
        """Initial statistics and resyn2 result of ``circuit`` (computed once, then cached)."""
        if circuit not in self._ref:
            b = self.backend
            b.load(circuit)
            s0, g0 = b.stats(), b.graph_stats()
            r2 = b.evaluate(circuit, RESYN2)
            base_a = max(1.0, (s0.num_and - r2.num_and) / self.horizon)
            base_l = max(1.0, (s0.levels - r2.levels) / self.horizon)
            self._ref[circuit] = {"s0": s0, "g0": g0, "resyn2": r2, "base_and": base_a,
                                  "base_lev": base_l}
        return self._ref[circuit]

    # ------------------------------------------------------------------------------------- gym
    def reset(self, *, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        if seed is not None:
            self._rng = np.random.default_rng(seed)
            self.features.rng = np.random.default_rng(seed + 7919)  # 'random' state mode
        options = options or {}
        if "circuit" in options:
            circuit = str(Path(options["circuit"]))
        elif self.sampling == "cycle":
            circuit = self.circuits[self._cycle % len(self.circuits)]
            self._cycle += 1
        else:
            circuit = self.circuits[int(self._rng.integers(len(self.circuits)))]
        ref = self.reference(circuit)
        self.backend.load(circuit)
        self.circuit = circuit
        s0 = ref["s0"]
        self.trace = EpisodeTrace(horizon=self.horizon, s0=s0, g0=ref["g0"], cur=s0, prev=s0,
                                  g=ref["g0"], best_and=s0.num_and)
        return self.features(self.trace), self._info()

    def step(self, action: int):
        if self.trace is None:
            raise RuntimeError("call reset() first")
        if self.trace.t >= self.horizon:
            raise RuntimeError("episode already finished; call reset()")
        action = int(action)
        self.backend.apply(action)
        tr, ref = self.trace, self._ref[self.circuit]
        tr.prev, tr.cur = tr.cur, self.backend.stats()
        tr.g = self.backend.graph_stats() if self.features.mode in ("full", "drills") else tr.g
        tr.actions.append(action)
        tr.t += 1
        tr.best_and = min(tr.best_and, tr.cur.num_and)
        reward = _signed_sqrt(tr.prev.num_and - tr.cur.num_and, ref["base_and"])
        if self.level_weight:
            reward += self.level_weight * _signed_sqrt(tr.prev.levels - tr.cur.levels, ref["base_lev"])
        terminated = tr.t >= self.horizon
        if terminated:
            self.episodes += 1
        return self.features(tr), float(reward), terminated, False, self._info()

    # ------------------------------------------------------------------------------------ misc
    def _info(self) -> dict:
        tr, ref = self.trace, self._ref[self.circuit]
        return {"circuit": self.circuit, "t": tr.t, "num_and": tr.cur.num_and,
                "levels": tr.cur.levels, "recipe": list(tr.actions),
                "resyn2_and": ref["resyn2"].num_and, "resyn2_levels": ref["resyn2"].levels,
                "init_and": ref["s0"].num_and}

    @property
    def state_mode(self) -> str:
        return self.features.mode

    def final_stats(self) -> AigStats:
        return self.trace.cur
