# lsrl: DQN-family reinforcement learning for logic synthesis ordering

The logic synthesis tool [ABC](https://github.com/berkeley-abc/abc) shrinks a circuit with commands such as
`balance`, `rewrite`, `refactor` and `resub`. The order of these commands changes the result. This project asks:

1. How much does the order matter?
2. Can a reinforcement learning (RL) agent learn a good order by looking at the circuit, or does it only memorize one fixed sequence?

Agents (DQN, Double DQN, Dueling Double DQN, DDQL, PPO) are trained on the EPFL benchmark circuits and tested on
modules of [BLogic MCU](https://github.com/BLogic-Microelectronic/BLogic-MCU), a RISC-V microcontroller.
The baseline is `resyn2`, ABC's standard ten-command script.

## Results

| Experiment | Question | Result |
|---|---|---|
| E1 | Does order matter? | Same commands, different order: AND count changes by more than 5% in 11 of 23 circuits |
| E2 | Is circuit state useful on training circuits? | Yes, 4.5–5.3 points over a fixed sequence, but mostly from two circuits |
| E3 | RL or search, 500 evaluations each? | The DQN family beats random search; no significant difference from Monte Carlo tree search (MCTS) |
| E4 | Does the policy transfer to unseen modules? | No, it falls 4.6–5.7 points behind a fixed sequence |
| E5 | How much could state information add at best? | About 2.1 points over the best shared sequence (estimate) |
| E6 | What if search gets a larger budget? | MCTS catches up at 1000 evaluations and is ahead at 2000 |

On FPGA (Vivado, after place and route), the best recipes out of 10,000 evaluations per module use fewer LUTs in total
over eight modules than `resyn2`: 8.7% for the DQN family, 7.2% for MCTS and 9.1% for random search. The saving comes
from searching for a recipe on each module and is not specific to RL. The `resyn2` and agent versions of the RISC-V decoder were also run side by side on a KV260 board:
454 million random inputs, no mismatch.

Full tables and figures are in [`results_full/report/`](results_full/report/summary.md) (in Turkish).
The raw records of every run (command sequences and gate counts) are the `.jsonl` files in `results_full/e1` to `e6`.

The delays in the Vivado files come from single runs with a loose 100 ns limit and are not suited for comparing methods.

## Repository layout

```
lsrl/          RL environment, state features, agents, MCTS and other baselines
experiments/   experiment scripts E1–E6
configs/       circuit lists and experiment settings
scripts/       build abc_py, prepare circuits, export netlists, Vivado evaluation
analysis/      statistics, tables and figures
fpga_demo/     KV260 board demo
tests/         unit tests
```

## Setup (Ubuntu / WSL)

```bash
conda create -n lsrl python=3.11 -y          # -n: environment name, -y: skip the confirmation
conda activate lsrl
pip install -r requirements.txt              # -r: read the package list from a file
bash scripts/build_abc_py.sh                 # builds ABC and its Python binding
export LSRL_ABC_PY=$HOME/tools/abc_py/build  # folder that contains the built abc_py module
sudo apt install -y yosys                    # or: pip install yowasp-yosys
```

You also need [sv2v](https://github.com/zachjs/sv2v/releases) on your `PATH`.
Tested with ABC `bd23a97`, Yosys 0.33 and sv2v 0.0.13.

## Usage

```bash
# 1. Prepare the circuits
git clone https://github.com/BLogic-Microelectronic/BLogic-MCU.git ~/BLogic-MCU
python scripts/prepare_data.py --blogic ~/BLogic-MCU   # --blogic: BLogic source folder; omit it to prepare EPFL only

# 2. Test and run
python -m pytest -q                        # -q: short output
bash experiments/run_all.sh quick          # small run, writes to results/
bash experiments/run_all.sh full 8         # full run with 8 workers (about 5.5 hours), writes to results_full/

# 3. Compare LUT count and delay in Vivado
bash scripts/export_all_demo.sh results_full   # writes demo_all.zip
# then, in the Vivado 2024.1 Tcl shell, inside the extracted folder: source vivado_eval.tcl
python scripts/export_search_demo.py           # same for the MCTS and random-search recipes, writes demo_search/
# then, inside demo_search: source vivado_search.tcl

# 4. Random-state control with new noise in every run (uses the stored policies)
python experiments/random_control.py

# 5. Significance tests (Wilcoxon, Holm) and totals quoted in the paper, from the stored records
python analysis/paper_tests.py --results results_full
```

An interrupted run continues where it stopped when you repeat the same command.
For the board demo, see [`fpga_demo/README.md`](fpga_demo/README.md).

## Credits and license

The method builds on published work, mainly DRiLLS (state features), AlphaSyn (reward and MCTS backup),
*Rethinking Reinforcement Learning based Logic Synthesis* (the claims tested here) and the original DQN, Double DQN,
Dueling DQN and Deep Double Q-learning papers. PPO comes from Stable-Baselines3 and the statistics from rliable.
All sources and licenses are listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

The code is released under the MIT license. Circuits generated from BLogic MCU (GPL-3.0) are not included; the scripts
generate them from your own copy.
