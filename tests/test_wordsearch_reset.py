from types import SimpleNamespace
from unittest.mock import patch


def test_incorrect_attempts_reset_between_games():
    with patch("nltk.download"):
        from textarena.envs.WordSearch import env

    vocabulary = ["apple", "peach", "plum", "pear", "melon"]
    with patch.object(env, "words", SimpleNamespace(words=lambda _: vocabulary)):
        game = env.WordSearchEnv()

    for _ in range(2):
        game.reset(num_players=1, seed=7, lang_mapping={0: "en"})
        assert game.num_incorrect_tries == 20
        for i in range(20):
            row, col = divmod(i, 5)
            done, _ = game.step(f"[{row} {col} {row} {col}]")
            assert done == (i == 19)
        assert game.state.rewards == {0: 0}
