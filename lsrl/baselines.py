# SPDX-License-Identifier: MIT
"""Non-learning reference methods.

Budget convention (as in the recipe-optimisation literature): one *recipe evaluation* = loading the
initial AIG and applying a complete recipe of length L. RL training with E episodes therefore uses E
recipe evaluations, the same as random search with budget E. ABC transformation calls are reported
as well (``abc_calls``) because greedy search spends them differently.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

from .abc_backend import N_ACTIONS, RESYN2


def resyn2(backend, circuit: str) -> dict:
    s = backend.evaluate(circuit, RESYN2)
    return {"method": "resyn2", "num_and": s.num_and, "levels": s.levels, "recipe": list(RESYN2),
            "evals": 1, "abc_calls": len(RESYN2)}


def random_search(backend, circuit: str, budget: int, horizon: int, rng: np.random.Generator) -> dict:
    """Uniformly random recipes; returns the best one and the best-so-far curve."""
    best, best_seq, best_lev, curve = None, None, None, []
    for _ in range(budget):
        seq = rng.integers(0, N_ACTIONS, size=horizon).tolist()
        s = backend.evaluate(circuit, seq)
        if best is None or s.num_and < best or (s.num_and == best and s.levels < best_lev):
            best, best_seq, best_lev = s.num_and, seq, s.levels
        curve.append(best)
    return {"method": "random_search", "num_and": best, "levels": best_lev, "recipe": best_seq,
            "evals": budget, "abc_calls": budget * horizon, "curve": curve}


def greedy(backend, circuit: str, horizon: int) -> dict:
    """Myopic search: at every step apply the transformation with the largest immediate area gain."""
    prefix: list[int] = []
    calls = 0
    for _ in range(horizon):
        scores = []
        for a in range(N_ACTIONS):
            s = backend.evaluate(circuit, prefix + [a])
            calls += len(prefix) + 1
            scores.append((s.num_and, s.levels, a))
        prefix.append(min(scores)[2])
    s = backend.evaluate(circuit, prefix)
    return {"method": "greedy", "num_and": s.num_and, "levels": s.levels, "recipe": prefix,
            "evals": horizon * N_ACTIONS, "abc_calls": calls + horizon}


def permutation_test(backend, circuit: str, base: Sequence[int], n_perm: int,
                     rng: np.random.Generator) -> dict:
    """Apply ``n_perm`` random permutations of the same multiset of transformations."""
    base = list(base)
    ref = backend.evaluate(circuit, base)
    values, levels = [], []
    for _ in range(n_perm):
        seq = list(rng.permutation(base))
        s = backend.evaluate(circuit, seq)
        values.append(s.num_and)
        levels.append(s.levels)
    return {"base_and": ref.num_and, "base_levels": ref.levels, "perm_and": values,
            "perm_levels": levels}
