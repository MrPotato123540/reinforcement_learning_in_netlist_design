# SPDX-License-Identifier: MIT
"""Access to Berkeley ABC.

Two interchangeable backends implement the same small interface:

``AbcPyBackend``  (default)
    Calls ABC in-process through the ``abc_py`` binding (https://github.com/krzhu/abc_py, MIT).
    The current AIG stays in memory between commands, so one transformation costs only the ABC
    algorithm itself (tens of ms for circuits with a few thousand nodes).

``CliBackend``
    Re-runs the ``abc`` executable for every query. It is ~30x slower but needs no compiled binding;
    it is used to cross-check ``AbcPyBackend`` in the test-suite and as a fallback.

Both expose: ``load(path)``, ``apply(action)``, ``stats()``, ``graph_stats()`` and ``evaluate(path, seq)``.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

# The seven primitive AIG transformations used by DRiLLS, AlphaSyn, ABC-RL, ORL-LO (pre-training) ...
ACTIONS: tuple[str, ...] = (
    "balance", "rewrite", "rewrite -z", "refactor", "refactor -z", "resub", "resub -z",
)
ACTION_ABBR: tuple[str, ...] = ("b", "rw", "rwz", "rf", "rfz", "rs", "rsz")
N_ACTIONS = len(ACTIONS)

# ABC's resyn2 script, as defined in abc.rc: "b; rw; rf; b; rw; rwz; b; rfz; rwz; b"
RESYN2: tuple[int, ...] = (0, 1, 3, 0, 1, 2, 0, 4, 2, 0)

# abc_py's AigNodeType: 0 const1, 1 PO, 2 PI, 3 AND (no inverted fan-in), 4 AND (fan-in 0 inverted),
# 5 AND (both fan-ins inverted). See abc_py/src/interface/AbcInterface.h.
_AND_TYPES = {3: 0, 4: 1, 5: 2}  # node type -> number of inverted fan-in edges


@dataclass(frozen=True)
class AigStats:
    num_and: int
    levels: int
    num_in: int
    num_out: int


def recipe_str(seq: Sequence[int]) -> str:
    return "; ".join(ACTION_ABBR[a] for a in seq)


# ============================================================================== in-process backend
_ABC_PY_SINGLETON = None


def _import_abc_py():
    """Import abc_py, also looking in $LSRL_ABC_PY (directory that contains the built .so)."""
    extra = os.environ.get("LSRL_ABC_PY")
    if extra and extra not in sys.path:
        sys.path.insert(0, extra)
    import abc_py  # noqa: WPS433 (runtime import is intentional)
    return abc_py


class AbcPyBackend:
    """ABC through abc_py. ABC keeps global state, so one interface object is shared per process."""

    name = "abc_py"

    def __init__(self) -> None:
        global _ABC_PY_SINGLETON
        if _ABC_PY_SINGLETON is None:
            abc_py = _import_abc_py()
            _ABC_PY_SINGLETON = abc_py.AbcInterface()
            _ABC_PY_SINGLETON.start()
        self._abc = _ABC_PY_SINGLETON
        self.calls = 0  # number of ABC transformations executed (runtime budget accounting)

    def load(self, path: str | Path) -> None:
        if not self._abc.read(str(path)):
            raise RuntimeError(f"abc_py could not read {path}")
        if self._abc.aigStats().numLat:
            raise ValueError(f"{path} is sequential; convert it with ABC 'comb' first")

    def apply(self, action: int) -> None:
        a = self._abc
        if action == 0:
            a.balance()
        elif action == 1:
            a.rewrite()
        elif action == 2:
            a.rewrite(z=True)
        elif action == 3:
            a.refactor()
        elif action == 4:
            a.refactor(z=True)
        elif action == 5:
            a.resub()
        elif action == 6:
            a.resub(z=True)
        else:
            raise ValueError(f"unknown action {action}")
        self.calls += 1

    def stats(self) -> AigStats:
        s = self._abc.aigStats()
        return AigStats(int(s.numAnd), int(s.lev), int(s.numIn), int(s.numOut))

    def graph_stats(self) -> tuple[float, float, float]:
        """Structural statistics of the current AIG (one O(n) pass over the nodes).

        Returns (mean fan-out of AND nodes, fraction of AND nodes with fan-out > 1, fraction of
        inverted AND fan-in edges). The last one is the AIG analogue of DRiLLS' "%NOT" feature.
        """
        a = self._abc
        n_and = shared = fanout = inverted = 0
        for i in range(a.numNodes()):
            node = a.aigNode(i)
            inv = _AND_TYPES.get(node.nodeType())
            if inv is None:
                continue
            fo = node.numFanouts()
            n_and += 1
            fanout += fo
            shared += fo > 1
            inverted += inv
        if n_and == 0:
            return 0.0, 0.0, 0.0
        return fanout / n_and, shared / n_and, inverted / (2 * n_and)

    def evaluate(self, path: str | Path, seq: Sequence[int]) -> AigStats:
        self.load(path)
        for act in seq:
            self.apply(act)
        return self.stats()


# ============================================================================== command-line backend
_STATS_RE = re.compile(r"i/o\s*=\s*(\d+)\s*/\s*(\d+).*?and\s*=\s*(\d+).*?lev\s*=\s*(\d+)", re.S)


def find_abc_binary(explicit: str | None = None) -> str:
    for cand in [explicit, os.environ.get("LSRL_ABC_BIN"), "abc", "yosys-abc"]:
        if cand and (shutil.which(cand) or Path(cand).is_file()):
            return shutil.which(cand) or cand
    raise FileNotFoundError("ABC binary not found (set LSRL_ABC_BIN or install abc / yosys-abc)")


class CliBackend:
    """ABC through its executable. Keeps the current recipe and replays it on every query."""

    name = "cli"

    def __init__(self, abc_bin: str | None = None) -> None:
        self.abc_bin = find_abc_binary(abc_bin)
        self.path: Path | None = None
        self.seq: list[int] = []
        self.calls = 0
        self._cache: AigStats | None = None

    def _run(self, path: Path, seq: Sequence[int]) -> AigStats:
        script = "; ".join([f"read {path.name}", "strash", *[ACTIONS[a] for a in seq], "print_stats"])
        out = subprocess.run([self.abc_bin, "-c", script], cwd=path.parent,
                             capture_output=True, text=True, check=True).stdout
        m = _STATS_RE.findall(out)
        if not m:
            raise RuntimeError(f"cannot parse ABC output:\n{out[-500:]}")
        i, o, a, lev = map(int, m[-1])
        return AigStats(a, lev, i, o)

    def load(self, path: str | Path) -> None:
        self.path, self.seq = Path(path).resolve(), []
        self._cache = self._run(self.path, [])

    def apply(self, action: int) -> None:
        if not 0 <= action < N_ACTIONS:
            raise ValueError(f"unknown action {action}")
        self.seq.append(action)
        self.calls += 1
        self._cache = None

    def stats(self) -> AigStats:
        if self._cache is None:
            self._cache = self._run(self.path, self.seq)
        return self._cache

    def graph_stats(self) -> tuple[float, float, float]:
        return 0.0, 0.0, 0.0  # not available through print_stats

    def evaluate(self, path: str | Path, seq: Sequence[int]) -> AigStats:
        self.load(path)
        for act in seq:
            self.apply(act)
        return self.stats()


def make_backend(kind: str = "abc_py"):
    if kind == "abc_py":
        return AbcPyBackend()
    if kind == "cli":
        return CliBackend()
    raise ValueError(f"unknown backend {kind!r}")
