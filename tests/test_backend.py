# SPDX-License-Identifier: MIT
import pytest

from conftest import MEDIUM, SMALL, needs_abc_py, needs_data
from lsrl.abc_backend import ACTIONS, RESYN2, AbcPyBackend, CliBackend, find_abc_binary, recipe_str


def _cli_available() -> bool:
    try:
        find_abc_binary()
        return True
    except FileNotFoundError:
        return False


def test_resyn2_definition():
    assert recipe_str(RESYN2) == "b; rw; rf; b; rw; rwz; b; rfz; rwz; b"
    assert len(ACTIONS) == 7


@needs_data
@needs_abc_py
@pytest.mark.skipif(not _cli_available(), reason="ABC executable not found")
@pytest.mark.parametrize("seq", [list(RESYN2), [6, 5, 4, 3, 2, 1, 0, 2, 4, 6]])
def test_abc_py_matches_cli(seq):
    """The in-process binding must give exactly the same AIG size as the ABC executable."""
    py, cli = AbcPyBackend(), CliBackend()
    for c in (SMALL, MEDIUM):
        a, b = py.evaluate(c, seq), cli.evaluate(c, seq)
        assert (a.num_and, a.levels, a.num_in, a.num_out) == (b.num_and, b.levels, b.num_in, b.num_out)


@needs_data
@needs_abc_py
def test_deterministic_and_counts_calls():
    py = AbcPyBackend()
    before = py.calls
    s1 = py.evaluate(MEDIUM, RESYN2)
    s2 = py.evaluate(MEDIUM, RESYN2)
    assert s1 == s2
    assert py.calls - before == 2 * len(RESYN2)
    mean_fo, shared, inverted = py.graph_stats()
    assert mean_fo > 0 and 0 <= shared <= 1 and 0 <= inverted <= 1
