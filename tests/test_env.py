# SPDX-License-Identifier: MIT
import numpy as np
import pytest
from gymnasium.utils.env_checker import check_env

from conftest import MEDIUM, SMALL, needs_abc_py, needs_data
from lsrl.abc_backend import RESYN2
from lsrl.env import LogicSynthEnv
from lsrl.features import STATE_MODES

pytestmark = [needs_data, needs_abc_py]


@pytest.mark.parametrize("mode", STATE_MODES)
def test_gymnasium_api(mode):
    env = LogicSynthEnv([SMALL, MEDIUM], state_mode=mode, seed=0)
    check_env(env, skip_render_check=True)


def test_resyn2_actions_reproduce_resyn2():
    env = LogicSynthEnv([MEDIUM], seed=0)
    obs, info = env.reset()
    ret = 0.0
    for t, a in enumerate(RESYN2):
        obs, r, term, trunc, info = env.step(a)
        ret += r
        assert term == (t == len(RESYN2) - 1) and not trunc
    assert info["num_and"] == info["resyn2_and"]
    assert ret > 0  # area went down, so the normalised gains sum to a positive return
    with pytest.raises(RuntimeError):
        env.step(0)


def test_reward_sign_follows_area_change():
    env = LogicSynthEnv([MEDIUM], seed=0)
    env.reset()
    prev = env.trace.cur.num_and
    for a in [1, 3, 5]:
        _, r, *_ = env.step(a)
        cur = env.trace.cur.num_and
        assert np.sign(r) == np.sign(prev - cur)
        prev = cur


def test_time_mode_is_one_hot_time_index():
    env = LogicSynthEnv([SMALL], state_mode="time", seed=0)
    obs, _ = env.reset()
    for t in range(env.horizon):
        assert obs.argmax() == t and obs.sum() == 1
        obs, *_ = env.step(0)
    assert obs.argmax() == env.horizon


def test_full_state_contains_time_and_history():
    env = LogicSynthEnv([SMALL], state_mode="full", seed=0)
    obs0, _ = env.reset()
    obs1, *_ = env.step(4)
    L = env.horizon
    assert obs0[0] == 1 and obs1[1] == 1                       # one-hot time index
    last_action = obs1[L + 1 + 5 + 6: L + 1 + 5 + 6 + 7]       # after time, dyn(5), structure(6)
    assert last_action.argmax() == 4 and last_action.sum() == 1
