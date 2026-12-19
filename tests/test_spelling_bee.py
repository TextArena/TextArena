import unittest
from unittest.mock import patch

from textarena.envs.SpellingBee.env import SpellingBeeEnv


class TestSpellingBee(unittest.TestCase):
    def setUp(self):
        # Keep the dictionary offline and the available letters deterministic.
        with patch("textarena.envs.SpellingBee.env.EnglishDictionary") as dictionary:
            dictionary.return_value.is_english_word.side_effect = {"cat", "face"}.__contains__
            self.env = SpellingBeeEnv(num_letters=7)
        with patch.object(self.env, "_generate_allowed_letters", return_value=set("acefgnt")):
            self.env.reset(num_players=2)
        self.env.step("[cat]")

    def test_quoted_previous_word(self):
        self.env.step("After [cat], I play [FACE].")
        self.assertEqual(self.env.state.game_state["word_history"], ["cat", "face"])
        self.assertEqual(self.env.state.current_player_id, 0)

    def test_last_word_still_has_to_be_valid(self):
        self.env.step("I considered [face] but submit [cat].")
        self.assertEqual(self.env.state.game_state["word_history"], ["cat"])
        self.assertEqual(self.env.state.current_player_id, 1)
        self.assertEqual(self.env.state.error_count, 1)
