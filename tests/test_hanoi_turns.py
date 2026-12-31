from textarena.envs.TowerOfHanoi.env import TowerOfHanoiEnv


def test_solution_in_one_response_does_not_bypass_turn_budget():
    env = TowerOfHanoiEnv(num_disks=2, max_turns=2)
    env.reset(num_players=1)
    solution = "[A B] [A C] [B C]"
    assert not env.step(solution)[0]
    assert env.state.game_state["towers"] == {"A": [2, 1], "B": [], "C": []}
    assert env.step(solution)[0]
    assert env.state.rewards == {0: 0.0}


def test_last_allowed_move_can_win():
    env = TowerOfHanoiEnv(num_disks=2, max_turns=3)
    env.reset(num_players=1)
    assert not env.step("[a,b]")[0]
    assert not env.step("[A C]")[0]
    assert env.step("[B C]")[0]
    assert env.state.rewards == {0: 1}


def test_turn_limit_scores_only_completed_disks():
    env = TowerOfHanoiEnv(num_disks=2, max_turns=2)
    env.reset(num_players=1)
    assert not env.step("[A B]")[0]
    assert env.step("[A C]")[0]
    assert env.state.rewards == {0: 0.5}


def test_illegal_move_does_not_consume_final_turn():
    env = TowerOfHanoiEnv(num_disks=2, max_turns=3)
    env.reset(num_players=1)
    env.step("[A B]")
    env.step("[A C]")
    assert not env.step("[C B]")[0]
    assert env.state.turn == 2
    assert env.step("[B C]")[0]
    assert env.state.rewards == {0: 1}
