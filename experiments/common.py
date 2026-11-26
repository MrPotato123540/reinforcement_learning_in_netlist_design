# SPDX-License-Identifier: MIT
"""Shared plumbing for the experiment scripts: config loading and a small parallel job runner."""
from __future__ import annotations

import argparse
import multiprocessing as mp
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path
from typing import Callable, Iterable

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lsrl.agents import DQNConfig  # noqa: E402
from lsrl.utils import append_jsonl, read_jsonl  # noqa: E402


def parse_args(description: str) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument("--profile", choices=["quick", "full"], default="quick")
    ap.add_argument("--config", type=Path, default=ROOT / "configs" / "experiments.yaml")
    ap.add_argument("--out", type=Path, default=None, help="output directory (default results/<exp>)")
    ap.add_argument("--workers", type=int, default=max(1, (mp.cpu_count() or 2)))
    ap.add_argument("--resume", action="store_true", help="skip jobs already present in the output")
    return ap.parse_args()


def load_config(path: Path, experiment: str, profile: str) -> tuple[dict, dict]:
    cfg = yaml.safe_load(path.read_text())
    return cfg["common"], cfg[experiment][profile]


def agent_config(common: dict) -> DQNConfig:
    a = dict(common["agent"])
    a["hidden"] = tuple(a["hidden"])
    return DQNConfig(**a)


def _init_worker() -> None:
    """Pin each worker to one intra-op thread: parallelism comes from the process pool."""
    import torch
    torch.set_num_threads(1)


def run_jobs(jobs: list[dict], worker: Callable[[dict], list[dict]], out_file: Path, workers: int,
             resume: bool, key: Callable[[dict], tuple], max_retries: int = 3) -> None:
    """Run ``worker(job)`` for every job (in parallel processes) and append results to JSONL.

    ABC is native code and can (rarely, non-deterministically) segfault. A dead worker breaks a
    ``ProcessPoolExecutor`` immediately (instead of hanging forever like ``multiprocessing.Pool``),
    so the unfinished jobs are resubmitted to a fresh pool, each at most ``max_retries`` times.
    """
    done = {key(r) for r in read_jsonl(out_file)} if resume else set()
    if not resume and out_file.exists():
        out_file.unlink()
    todo = [j for j in jobs if key(j) not in done]
    print(f"[run] {len(todo)} jobs ({len(jobs) - len(todo)} already done) -> {out_file}", flush=True)
    t0, n_done, n_total = time.time(), 0, len(todo)
    tries = {id(j): 0 for j in todo}
    ctx = mp.get_context("spawn")  # one ABC instance per process
    while todo:
        failed = []
        with ProcessPoolExecutor(max_workers=min(workers, len(todo)), mp_context=ctx,
                                 initializer=_init_worker) as pool:
            futs = {pool.submit(worker, j): j for j in todo}
            for fut in as_completed(futs):
                job = futs[fut]
                try:
                    records = fut.result()
                except BrokenProcessPool:
                    failed.append(job)
                    continue
                for r in records:
                    append_jsonl(out_file, r)
                n_done += 1
                r0 = records[0] if records else {}
                print(f"[run] {n_done:4d}/{n_total}  {time.time() - t0:7.0f}s  "
                      f"{r0.get('circuit_name', '')} {r0.get('method', r0.get('state_mode', ''))} "
                      f"seed={r0.get('seed', '')}", flush=True)
        todo = []
        for job in failed:
            tries[id(job)] += 1
            if tries[id(job)] > max_retries:
                print(f"[run] GIVING UP after {max_retries} retries: {key(job)}", flush=True)
            else:
                todo.append(job)
        if todo:
            print(f"[run] a worker crashed (native code); retrying {len(todo)} unfinished job(s)",
                  flush=True)


def as_list(x: Iterable) -> list:
    return list(x) if not isinstance(x, (str, bytes)) else [x]
