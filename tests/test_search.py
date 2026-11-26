# SPDX-License-Identifier: MIT
import numpy as np

from lsrl.search import random_recipe_search, uct_search

TARGET = (3, 1, 4, 1, 5)


def toy(seq):
    """Toy objective: number of positions matching TARGET (max 5). Integer scale, so c = 2."""
    return float(sum(int(a == b) for a, b in zip(seq, TARGET)))


def test_uct_finds_optimum_and_counts_distinct_evaluations():
    res = uct_search(toy, horizon=5, budget=400, rng=np.random.default_rng(0), n_actions=7, c=2.0)
    assert res["value"] == 5.0 and tuple(res["recipe"]) == TARGET
    assert res["evals"] == 400 and len(res["curve"]) == res["evals"]
    assert all(b >= a for a, b in zip(res["curve"], res["curve"][1:]))  # best-so-far is monotone


def test_uct_beats_random_search_on_toy_at_equal_budget():
    wins = 0
    for s in range(5):
        u = uct_search(toy, 5, 150, np.random.default_rng(s), n_actions=7, c=2.0)["value"]
        r = random_recipe_search(toy, 5, 150, np.random.default_rng(s), n_actions=7)["value"]
        wins += u >= r
    assert wins >= 4
