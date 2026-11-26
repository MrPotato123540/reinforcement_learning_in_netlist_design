#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the AIG datasets used in all experiments.

Two sources are processed:

* EPFL Combinational Benchmark Suite (MIT): the official ``.aig`` files are re-hashed with ABC
  (``strash``) so that every circuit enters the environment in the same canonical form.
* BLogic MCU (GPL-3.0-only original work + Solderpad CV32E40P): selected RTL modules are converted
  SystemVerilog -> Verilog (sv2v) -> gate-level AIG (Yosys, *without* Yosys' internal ABC pass, so the
  AIG is unoptimised) -> combinational AIG (ABC ``comb``: flip-flop outputs become primary inputs and
  flip-flop inputs become primary outputs, which is the form ``abc_py`` can read).

Nothing produced here is committed to the repository: the BLogic-derived AIGs are derived works of
GPL/Solderpad RTL, so every user regenerates them from their own checkout.

Example
-------
    python scripts/prepare_data.py --blogic ~/BLogic-MCU --out data/aig
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
STATS_RE = re.compile(
    r"i/o\s*=\s*(\d+)\s*/\s*(\d+).*?lat\s*=\s*(\d+).*?and\s*=\s*(\d+).*?lev\s*=\s*(\d+)", re.S
)


# --------------------------------------------------------------------------------------------- tools
def find_tool(explicit: str | None, candidates: list[str], what: str) -> str:
    """Return the first executable found among ``explicit`` and ``candidates``."""
    for c in ([explicit] if explicit else []) + candidates:
        if c and (shutil.which(c) or Path(c).is_file()):
            return shutil.which(c) or str(Path(c).resolve())
    sys.exit(f"[prepare_data] {what} not found (tried {([explicit] if explicit else []) + candidates})")


def run(cmd: list[str], cwd: Path | None = None, log: Path | None = None) -> str:
    """Run a command, raise with the tail of its output if it fails."""
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    out = p.stdout + p.stderr
    if log is not None:
        log.write_text(out)
    if p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {' '.join(cmd)}\n{out[-1500:]}")
    return out


def abc_stats(abc: str, aig: Path) -> dict:
    """Read an AIG with ABC and return i/o, latch, AND-node and level counts."""
    out = run([abc, "-c", f"read {aig.name}; strash; print_stats"], cwd=aig.parent)
    m = STATS_RE.findall(out)
    if not m:
        raise RuntimeError(f"could not parse ABC stats for {aig}:\n{out[-800:]}")
    i, o, lat, a, lev = map(int, m[-1])
    return {"num_in": i, "num_out": o, "num_latches": lat, "num_and": a, "levels": lev}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# --------------------------------------------------------------------------------------------- EPFL
def prepare_epfl(epfl_root: Path, split: dict, out: Path, abc: str) -> list[dict]:
    entries = []
    dst_dir = out / "epfl"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for subset in ("train", "holdout"):
        for rel in split[subset]:
            src = epfl_root / f"{rel}.aig"
            name = "epfl_" + Path(rel).name
            dst = dst_dir / f"{name}.aig"
            shutil.copy(src, dst_dir / f"_{name}_src.aig")
            run([abc, "-c", f"read _{name}_src.aig; strash; write_aiger {dst.name}"], cwd=dst_dir)
            (dst_dir / f"_{name}_src.aig").unlink()
            st = abc_stats(abc, dst)
            entries.append({"name": name, "set": f"epfl_{subset}", "path": str(dst.relative_to(out)),
                            "origin": "EPFL benchmark suite", "license": "MIT", **st,
                            "sha256": sha256(dst)})
            print(f"  [epfl/{subset:7s}] {name:28s} and={st['num_and']:7d} lev={st['levels']:5d}")
    return entries


# --------------------------------------------------------------------------------------------- BLogic
YOSYS_TEMPLATE = """\
read_verilog -sv {top}.v
hierarchy -check -top {top}
synth -flatten -noabc -top {top} -run begin:fine
{cut}
synth -flatten -noabc -top {top} -run fine:check
delete t:$print t:$check t:$assert t:$assume t:$cover
memory_map
opt
techmap
opt
async2sync
dfflegalize -cell $_DFF_P_ 01
techmap
opt_clean
setundef -undriven -zero
setundef -zero
aigmap
opt_clean
write_aiger -zinit {top}_seq.aig
"""

# Simulation-only cells ($display -> $print/$check, assertions) are removed before mapping, and
# remaining x/z constants are tied to 0 (AIGER has no x/z values).
#
# Cut inferred memories out of the netlist (SRAM macros in a real ASIC flow): every wire attached to a
# memory read/write port is exposed and cut, then the memory cells themselves are removed.
MEMORY_CUT = """\
select -set memports t:$mem_v2 %x:+[RD_DATA,RD_ADDR,RD_EN,WR_DATA,WR_ADDR,WR_EN] t:$mem_v2 %d
expose -cut @memports
delete t:$mem_v2
opt_clean
"""


def prepare_blogic(blogic_root: Path, spec: dict, out: Path, tools: dict, only: set[str]) -> list[dict]:
    entries = []
    work = out / "_work"
    work.mkdir(parents=True, exist_ok=True)
    dst_dir = out / "blogic"
    dst_dir.mkdir(parents=True, exist_ok=True)
    pkgs = [blogic_root / p for p in spec["cv32e40p_pkgs"]]
    incs = [blogic_root / p for p in spec.get("include_dirs", [])]

    for mod in spec["modules"]:
        name, top = mod["name"], mod["top"]
        if only and name not in only:
            continue
        files = ([*pkgs] if mod.get("use_packages") else []) + [blogic_root / f for f in mod["files"]]
        missing = [str(f) for f in files if not f.is_file()]
        if missing:
            print(f"  [blogic] {name:28s} SKIPPED, missing files: {missing}")
            continue
        try:
            # 1) SystemVerilog -> plain Verilog (packages, structs, interfaces resolved by sv2v)
            sv2v_cmd = [tools["sv2v"], f"--top={top}"] + [f"-I{i}" for i in incs] + [str(f) for f in files]
            (work / f"{top}.v").write_text(run(sv2v_cmd).replace("\r", ""))
            # 2) Verilog -> unoptimised sequential AIG (Yosys, relative paths for yowasp compatibility)
            script = YOSYS_TEMPLATE.format(top=top, cut=MEMORY_CUT if mod.get("cut_memories") else "")
            (work / f"{top}.ys").write_text(script)
            run([tools["yosys"], "-q", "-s", f"{top}.ys"], cwd=work, log=work / f"{top}.yosys.log")
            seq = work / f"{top}_seq.aig"
            seq_stats = abc_stats(tools["abc"], seq)
            # 3) sequential -> combinational AIG (latches cut into PI/PO pairs)
            dst = dst_dir / f"{name}.aig"
            shutil.copy(seq, dst_dir / f"_{name}_seq.aig")
            run([tools["abc"], "-c", f"read _{name}_seq.aig; strash; comb; write_aiger {dst.name}"], cwd=dst_dir)
            (dst_dir / f"_{name}_seq.aig").unlink()
            st = abc_stats(tools["abc"], dst)
            entries.append({"name": name, "set": "blogic", "top": top, "path": str(dst.relative_to(out)),
                            "origin": mod["origin"], "license": mod["license"],
                            "flip_flops_cut": seq_stats["num_latches"],
                            "memories_cut": bool(mod.get("cut_memories")), **st, "sha256": sha256(dst)})
            print(f"  [blogic] {name:28s} and={st['num_and']:7d} lev={st['levels']:5d} "
                  f"ff_cut={seq_stats['num_latches']:6d}")
        except RuntimeError as e:
            print(f"  [blogic] {name:28s} FAILED: {str(e).splitlines()[0]}")
            (work / f"{name}.error.txt").write_text(str(e))
    return entries


# --------------------------------------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--blogic", type=Path, help="path to a BLogic-MCU checkout (skip BLogic if omitted)")
    ap.add_argument("--epfl", type=Path, help="path to an lsils/benchmarks checkout (cloned if omitted)")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "aig")
    ap.add_argument("--sv2v", default=None)
    ap.add_argument("--yosys", default=None)
    ap.add_argument("--abc", default=None, help="ABC binary (abc or yosys-abc)")
    ap.add_argument("--only", nargs="*", default=[], help="only build these BLogic module names")
    args = ap.parse_args()

    tools = {"abc": find_tool(args.abc, ["abc", "yosys-abc"], "ABC")}
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"circuits": []}
    by_name = {c["name"]: c for c in manifest["circuits"]}

    epfl_root = args.epfl
    if epfl_root is None:
        epfl_root = ROOT / "data" / "raw" / "epfl"
        if not epfl_root.exists():
            print("[prepare_data] cloning EPFL benchmark suite (MIT) ...")
            run(["git", "clone", "--depth", "1", "https://github.com/lsils/benchmarks.git", str(epfl_root)])
    split = yaml.safe_load((ROOT / "configs" / "epfl_split.yaml").read_text())
    print("[prepare_data] EPFL")
    for e in prepare_epfl(epfl_root, split, args.out, tools["abc"]):
        by_name[e["name"]] = e

    if args.blogic:
        tools["sv2v"] = find_tool(args.sv2v, ["sv2v"], "sv2v")
        tools["yosys"] = find_tool(args.yosys, ["yosys", "yowasp-yosys"], "Yosys")
        spec = yaml.safe_load((ROOT / "configs" / "blogic_modules.yaml").read_text())
        print("[prepare_data] BLogic MCU")
        for e in prepare_blogic(args.blogic.resolve(), spec, args.out, tools, set(args.only)):
            by_name[e["name"]] = e

    manifest["circuits"] = sorted(by_name.values(), key=lambda c: (c["set"], c["num_and"]))
    manifest["tools"] = {k: v for k, v in tools.items()}
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"[prepare_data] wrote {manifest_path} ({len(manifest['circuits'])} circuits)")


if __name__ == "__main__":
    main()
