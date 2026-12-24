"""An observation wrapper must not carry one game's transcript into the next."""

import pytest

import textarena as ta
from textarena.wrappers.ObservationWrappers.classical_reasoning_eval_observation_wrapper import ClassicalReasoningEvalsObservationWrapper
from textarena.wrappers.ObservationWrappers.llm_observation_wrapper import (
    DiplomacyObservationWrapper,
    FirstLastObservationWrapper,
    GameBoardObservationWrapper,
    GameMessagesAndCurrentBoardObservationWrapper,
    GameMessagesObservationWrapper,
    LLMObservationWrapper,
    SettlersOfCatanObservationWrapper,
)


class TwoTurnState(ta.State):
    def reset(self, name):
        self.standard_resets(game_state={}, player_prompt_function=lambda player_id, game_state: f"{name} prompt")
        self.add_observation(message=f"{name} board", observation_type=ta.ObservationType.GAME_BOARD)


class TwoTurnEnv(ta.Env):
    """Every message names the game (the seed) it belongs to."""

    def reset(self, num_players, seed=None):
        self.name = f"game {seed}"
        self.state = TwoTurnState(num_players=num_players)
        self.state.reset(self.name)

    def step(self, action):
        self.state.add_observation(from_id=0, message=action, observation_type=ta.ObservationType.PLAYER_ACTION)
        self.state.add_observation(message=f"{self.name} message", observation_type=ta.ObservationType.GAME_MESSAGE)
        self.state.add_observation(message=f"{self.name} board", observation_type=ta.ObservationType.GAME_BOARD)
        return self.state.step()

    def get_prompt(self, player_id, history):  # used by DiplomacyObservationWrapper
        return f"{self.name} prompt\n{history}"


def play(env, seed):
    env.reset(num_players=1, seed=seed, lang_mapping={0: "en"})
    _, first = env.get_observation()
    env.step(f"move in game {seed}")
    _, second = env.get_observation()
    return first, second


@pytest.mark.parametrize(
    "wrapper",
    [
        ClassicalReasoningEvalsObservationWrapper,
        DiplomacyObservationWrapper,
        FirstLastObservationWrapper,
        GameBoardObservationWrapper,
        GameMessagesAndCurrentBoardObservationWrapper,
        GameMessagesObservationWrapper,
        LLMObservationWrapper,
        SettlersOfCatanObservationWrapper,
    ],
)
def test_second_game_matches_a_fresh_env(wrapper):
    reused = wrapper(TwoTurnEnv())
    play(reused, seed=1)

    assert play(reused, seed=2) == play(wrapper(TwoTurnEnv()), seed=2)


def test_transcript_still_grows_within_a_game():
    first, second = play(LLMObservationWrapper(TwoTurnEnv()), seed=1)

    assert second.startswith(first)
    assert "move in game 1" in second


@pytest.mark.parametrize("env_id", ["GuessTheNumber-v0", "GuessTheNumber-v0-train"])
def test_registered_env_starts_clean_after_reset(env_id):
    def first_observation(env, seed):
        env.reset(num_players=1, seed=seed, lang_mapping={0: "en"})
        return env.get_observation()[1]

    reused = ta.make(env_id)
    first_observation(reused, seed=1)
    reused.step("[7]")
    reused.get_observation()

    assert first_observation(reused, seed=2) == first_observation(ta.make(env_id), seed=2)
