import pytest

from textarena.envs.Countdown.env import CountdownEnv
from textarena.envs.Slitherlink.env import SlitherlinkEnv


@pytest.mark.parametrize("action", ["bad", "[0 0 +]", "[0 1 /]"])
def test_countdown_invalid_action_keeps_numeric_progress(action):
    env = CountdownEnv(numbers=[3, 2, 5], target=105)
    env.reset(num_players=1)
    assert not env.step(action)[0]
    assert env.step(action)[0]
    assert env.state.rewards == {0: 0.9}
    assert isinstance(env.state.game_info[0]["reason"], str)


@pytest.mark.parametrize("action", ["bad", "[h 99 99]"])
def test_slitherlink_invalid_action_keeps_partial_credit(action):
    env = SlitherlinkEnv(rows=3, cols=3)
    env.reset(num_players=1, seed=1)
    env.clues = [[0, 1, None], [None] * 3, [None] * 3]
    assert not env.step(action)[0]
    assert env.step(action)[0]
    assert env.state.rewards == {0: 0.5}
    assert isinstance(env.state.game_info[0]["reason"], str)
