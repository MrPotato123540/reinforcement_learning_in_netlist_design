# SPDX-License-Identifier: MIT
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lsrl.utils import DATA  # noqa: E402

SMALL = DATA / "epfl" / "epfl_ctrl.aig"         # 174 AND nodes, MIT licensed
MEDIUM = DATA / "epfl" / "epfl_priority.aig"    # 978 AND nodes


def _abc_py_available() -> bool:
    try:
        from lsrl.abc_backend import AbcPyBackend
        AbcPyBackend()
        return True
    except Exception:  # noqa: BLE001
        return False


needs_data = pytest.mark.skipif(not SMALL.exists(), reason="run scripts/prepare_data.py first")
needs_abc_py = pytest.mark.skipif(not _abc_py_available(), reason="abc_py not importable (set LSRL_ABC_PY)")
