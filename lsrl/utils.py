# SPDX-License-Identifier: MIT
"""Small helpers: dataset manifest, seeding and JSON-lines I/O."""
from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Iterable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("LSRL_DATA", ROOT / "data" / "aig"))


def load_manifest(data_dir: Path = DATA) -> list[dict]:
    path = data_dir / "manifest.json"
    if not path.exists():
        raise FileNotFoundError(f"{path} not found - run scripts/prepare_data.py first")
    circuits = json.loads(path.read_text())["circuits"]
    for c in circuits:
        c["abs_path"] = str((data_dir / c["path"]).resolve())
    return circuits


def select_circuits(names_or_sets: Iterable[str], max_and: int | None = None,
                    data_dir: Path = DATA) -> list[dict]:
    """Select circuits by name or by set name ('blogic', 'epfl_train', 'epfl_holdout')."""
    wanted = list(names_or_sets)
    out = []
    for c in load_manifest(data_dir):
        if (c["name"] in wanted or c["set"] in wanted) and (max_and is None or c["num_and"] <= max_and):
            out.append(c)
    missing = [w for w in wanted if not any(w in (c["name"], c["set"]) for c in out)]
    if missing:
        print(f"[lsrl] warning: not found or filtered out: {missing}")
    return out


def set_global_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
    except ImportError:  # pragma: no cover
        pass


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(record) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
