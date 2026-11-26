# SPDX-License-Identifier: MIT
import numpy as np

from conftest import MEDIUM, needs_abc_py, needs_data
from lsrl.abc_backend import N_ACTIONS, RESYN2, AbcPyBackend
from lsrl.baselines import greedy, permutation_test, random_search, resyn2

pytestmark = [needs_data, needs_abc_py]


def test_random_search_curve_is_monotone_and_budgeted():
    b = AbcPyBackend()
    res = random_search(b, str(MEDIUM), budget=15, horizon=10, rng=np.random.default_rng(0))
    assert len(res["curve"]) == 15 and res["evals"] == 15
    assert all(x >= y for x, y in zip(res["curve"], res["curve"][1:]))
    assert res["num_and"] == res["curve"][-1] == b.evaluate(MEDIUM, res["recipe"]).num_and


def test_greedy_first_step_is_best_single_step():
    b = AbcPyBackend()
    res = greedy(b, str(MEDIUM), horizon=3)
    first = min(range(N_ACTIONS), key=lambda a: (b.evaluate(MEDIUM, [a]).num_and,
                                                 b.evaluate(MEDIUM, [a]).levels, a))
    assert res["recipe"][0] == first and len(res["recipe"]) == 3


def test_permutations_keep_the_multiset():
    b = AbcPyBackend()
    res = permutation_test(b, str(MEDIUM), RESYN2, n_perm=5, rng=np.random.default_rng(1))
    assert res["base_and"] == resyn2(b, str(MEDIUM))["num_and"]
    assert len(res["perm_and"]) == 5
