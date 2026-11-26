# SPDX-License-Identifier: MIT
"""Search over recipes: UCT Monte Carlo tree search and a generic random search.

Both work on an arbitrary objective ``value(seq) -> float`` (larger is better), so the same code
optimises a recipe for one circuit (E3) or one *common* recipe for a whole set of circuits (E5).

UCT follows Kocsis & Szepesvari (2006). Because ABC transformations are deterministic and there is
no adversary, node values are backed up with the maximum instead of the mean, the choice argued for
in AlphaSyn (Pei et al., ICCAD 2023, Eq. 6). Written from the papers' descriptions; no code from
AlphaSyn or ABC-RL is used.

Budget = number of *distinct* complete recipes evaluated. A depth-L node is a complete recipe; once
evaluated it is marked solved, and a node whose children are all solved is solved too. Selection
skips solved children, so every iteration spends budget on a new recipe (no wasted revisits).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np

from .abc_backend import N_ACTIONS, RESYN2

# Exploration constant for the normalised circuit objective. Chosen once on four EPFL *training*
# circuits (ctrl, router, cavlc, priority; budget 200; c in {0.05, 0.2, 0.707}) and then frozen.
# It is never tuned on BLogic or held-out circuits.
C_UCT = 0.2


@dataclass
class _Node:
    n: int = 0
    total: float = 0.0
    best: float = -math.inf
    solved: bool = False
    children: dict = field(default_factory=dict)


def uct_search(value: Callable[[Sequence[int]], float], horizon: int, budget: int,
               rng: np.random.Generator, c: float = 1 / math.sqrt(2), backup: str = "max",
               n_actions: int = N_ACTIONS) -> dict:
    """Return the best recipe found, its value and the best-so-far curve (one point per evaluation)."""
    root, cache = _Node(), {}
    best_v, best_seq, curve = -math.inf, None, []
    guard = 0
    while len(cache) < budget and guard < 50 * budget:
        guard += 1
        node, path, seq = root, [root], []
        # 1) selection: descend while the node is fully expanded
        while len(seq) < horizon and len(node.children) == n_actions:
            ln = math.log(node.n)
            def score(item):  # noqa: E306
                ch = item[1]
                q = ch.best if backup == "max" else ch.total / ch.n
                return q + c * math.sqrt(ln / ch.n)
            open_children = [it for it in node.children.items() if not it[1].solved]
            a, node = max(open_children, key=score)
            path.append(node)
            seq.append(a)
        # 2) expansion: one untried action
        if len(seq) < horizon:
            untried = [a for a in range(n_actions) if a not in node.children]
            a = int(rng.choice(untried))
            node.children[a] = _Node()
            node = node.children[a]
            path.append(node)
            seq.append(a)
        # 3) simulation: uniformly random completion
        full = tuple(seq + rng.integers(0, n_actions, size=horizon - len(seq)).tolist())
        if full in cache:
            v = cache[full]
        else:
            v = cache[full] = float(value(full))
            if v > best_v:
                best_v, best_seq = v, list(full)
            curve.append(best_v)
        # 4) backpropagation (+ solved flags)
        if len(path) - 1 == horizon:
            path[-1].solved = True
        for nd in path:
            nd.n += 1
            nd.total += v
            nd.best = max(nd.best, v)
        for nd in reversed(path[:-1]):
            if len(nd.children) == n_actions and all(ch.solved for ch in nd.children.values()):
                nd.solved = True
            else:
                break
        if root.solved:
            break
    return {"value": best_v, "recipe": best_seq, "evals": len(cache), "curve": curve}


def random_recipe_search(value: Callable[[Sequence[int]], float], horizon: int, budget: int,
                         rng: np.random.Generator, n_actions: int = N_ACTIONS) -> dict:
    best_v, best_seq, curve = -math.inf, None, []
    for _ in range(budget):
        seq = rng.integers(0, n_actions, size=horizon).tolist()
        v = float(value(seq))
        if v > best_v:
            best_v, best_seq = v, seq
        curve.append(best_v)
    return {"value": best_v, "recipe": best_seq, "evals": budget, "curve": curve}


def circuit_objective(backend, circuit: str) -> tuple[Callable, dict]:
    """Objective for one circuit: area reduction relative to resyn2's total reduction.

    v = (A_resyn2 - A) / max(1, A_0 - A_resyn2): 0 means resyn2 quality, 1 means twice resyn2's gain.
    This keeps UCT's exploration constant meaningful across circuits of very different size.
    """
    a0 = backend.evaluate(circuit, []).num_and
    r2 = backend.evaluate(circuit, RESYN2).num_and
    scale = max(1.0, a0 - r2)
    stats: dict = {"init_and": a0, "resyn2_and": r2, "best_levels": None}

    def value(seq):
        s = backend.evaluate(circuit, seq)
        return (r2 - s.num_and) / scale

    return value, stats


def mcts(backend, circuit: str, budget: int, horizon: int, rng: np.random.Generator,
         c: float = C_UCT) -> dict:
    """UCT on one circuit; same return format as :func:`lsrl.baselines.random_search`."""
    value, st = circuit_objective(backend, circuit)
    scale = max(1.0, st["init_and"] - st["resyn2_and"])
    res = uct_search(value, horizon, budget, rng, c=c)
    to_and = lambda v: int(round(st["resyn2_and"] - v * scale))  # noqa: E731
    final = backend.evaluate(circuit, res["recipe"])
    return {"method": "mcts", "num_and": final.num_and, "levels": final.levels,
            "recipe": res["recipe"], "evals": res["evals"], "abc_calls": res["evals"] * horizon,
            "curve": [to_and(v) for v in res["curve"]]}
