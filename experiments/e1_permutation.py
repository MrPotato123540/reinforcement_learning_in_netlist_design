# SPDX-License-Identifier: MIT
"""E1 - Does the order of transformations matter?

Rethinking (Wang et al., 2022, Table 3) reports that permuting the operators of a sequence changes
the result only marginally ("permutation invariance"). We repeat the test with the multiset of
resyn2 (b x4, rw x2, rwz x2, rf x1, rfz x1) on EPFL and BLogic circuits: for each circuit,
``n_perm`` random orderings of exactly the same ten transformations are applied.
No learning is involved.
"""
from __future__ import annotations

import numpy as np

from common import ROOT, load_config, parse_args, run_jobs

from lsrl.abc_backend import RESYN2, make_backend
from lsrl.baselines import permutation_test
from lsrl.utils import select_circuits


def worker(job: dict) -> list[dict]:
    backend = make_backend("abc_py")
    rng = np.random.default_rng(job["seed"])
    res = permutation_test(backend, job["path"], RESYN2, job["n_perm"], rng)
    return [{"exp": "e1", "circuit_name": job["name"], "set": job["set"], "init_and": job["init_and"],
             "seed": job["seed"], "n_perm": job["n_perm"], **res}]


def main() -> None:
    args = parse_args(__doc__)
    _, cfg = load_config(args.config, "e1_permutation", args.profile)
    out = (args.out or ROOT / "results" / "e1") / "perm.jsonl"
    circuits = select_circuits(cfg["circuits"], max_and=cfg["max_and"])
    jobs = [{"name": c["name"], "set": c["set"], "path": c["abs_path"], "init_and": c["num_and"],
             "n_perm": cfg["n_perm"], "seed": cfg["seed"]} for c in circuits]
    jobs.sort(key=lambda j: -j["init_and"])  # longest first for better load balance
    run_jobs(jobs, worker, out, args.workers, args.resume,
             key=lambda r: (r.get("circuit_name", r.get("name")),))


if __name__ == "__main__":
    main()
