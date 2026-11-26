# SPDX-License-Identifier: MIT
"""LSRL: value-based reinforcement learning for ABC logic-synthesis recipe optimisation.

The package provides
  * an ABC backend (in-process via ``abc_py`` or through the ABC command line),
  * a Gymnasium environment whose state representation can be switched for ablation studies,
  * DQN-family agents (DQN, Double DQN, Dueling Double DQN, Deep Double Q-learning),
  * baselines (resyn2, equal-budget random search, greedy) and experiment helpers.
"""
__version__ = "0.1.0"
