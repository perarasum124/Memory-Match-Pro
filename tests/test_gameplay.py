"""Unit tests for the gameplay layer (ModeConfig and GameSession)."""

import os
import random
import unittest
from unittest.mock import MagicMock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from src.config import LevelConfig, MISMATCH_DELAY_MS
from src.entities.board import Board
from src.gameplay.modes import CLASSIC_MODE, ModeConfig
from src.gameplay.session import GameSession, GameState


class TestGameplay(unittest.TestCase):
    """Verify GameSession rules, progression, timing, attempts, and audio hooks."""

    @staticmethod
    def _center(card) -> tuple[int, int]:
        return (card.x + card.width // 2, card.y + card.height // 2)

    def _clear_current_board(self, session: GameSession, start_ms: int = 0) -> int:
        """Deterministically match all pairs on session.board."""
        t = start_ms
        for value in range(1, session.total_pairs + 1):
            c1, c2 = [c for c in session.board.cards if c.value == value]
            self.assertTrue(session.handle_click(self._center(c1), t))
            self.assertTrue(session.handle_click(self._center(c2), t + 10))
            t += 10 + MISMATCH_DELAY_MS
            session.update(0.2, t)
        return t

    def test_mode_config_validation(self) -> None:
        with self.assertRaises(ValueError):
            ModeConfig(mode_id="empty", name="Empty", levels=())
        with self.assertRaises(ValueError):
            ModeConfig(
                mode_id="bad_bonus",
                name="Bad",
                levels=(LevelConfig(pairs=2, time_limit=10),),
                time_bonus_per_match=-1.0,
            )

    def test_initial_classic_session_state(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(1))
        self.assertEqual(session.level_index, 0)
        self.assertEqual(session.total_levels, 4)
        self.assertEqual(session.total_pairs, 3)
        self.assertEqual(session.matched_pairs, 0)
        self.assertEqual(session.remaining_pairs, 3)
        self.assertEqual(session.attempts, 0)
        self.assertEqual(session.total_attempts, 0)
        self.assertEqual(session.total_matched_pairs, 0)
        self.assertEqual(session.time_remaining, 15.0)
        self.assertEqual(session.state, GameState.PLAYING)

    def test_start_level_invalid_index_raises(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(1))
        with self.assertRaises(IndexError):
            session.start_level(-1)
        with self.assertRaises(IndexError):
            session.start_level(4)

    def test_attempt_counting_match_and_mismatch(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(42))
        c_val1_a, c_val1_b = [c for c in session.board.cards if c.value == 1]
        c_val2 = next(c for c in session.board.cards if c.value == 2)

        # Selecting first card must NOT increment attempts
        self.assertTrue(session.handle_click(self._center(c_val1_a), 0))
        self.assertEqual(session.attempts, 0)
        self.assertEqual(session.total_attempts, 0)

        # Select mismatching second card -> still 0 until resolved
        self.assertTrue(session.handle_click(self._center(c_val2), 100))
        self.assertEqual(session.attempts, 0)

        # Finish forward flip animations before delay expires
        session.update(0.2, 300)

        # Resolve mismatch -> attempts increments, matched_pairs unchanged
        session.update(0.1, 100 + MISMATCH_DELAY_MS)
        self.assertEqual(session.attempts, 1)
        self.assertEqual(session.total_attempts, 1)
        self.assertEqual(session.matched_pairs, 0)
        self.assertEqual(session.remaining_pairs, 3)

        # Wait for reverse flip animations to finish
        session.update(0.25, 1300)

        # Match pair 1 -> attempts and matched_pairs increment
        self.assertTrue(session.handle_click(self._center(c_val1_a), 1400))
        self.assertTrue(session.handle_click(self._center(c_val1_b), 1450))
        session.update(0.1, 1450 + MISMATCH_DELAY_MS)
        self.assertEqual(session.attempts, 2)
        self.assertEqual(session.total_attempts, 2)
        self.assertEqual(session.matched_pairs, 1)
        self.assertEqual(session.total_matched_pairs, 1)
        self.assertEqual(session.remaining_pairs, 2)

    def test_timer_expiry_triggers_game_over_and_stops_elapsed(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(2))
        session.update(15.0, 15000)

        self.assertEqual(session.time_remaining, 0.0)
        self.assertEqual(session.state, GameState.GAME_OVER)
        self.assertAlmostEqual(session.total_elapsed_time, 15.0)

        # Further updates and clicks do not mutate state or elapsed time
        any_card = session.board.cards[0]
        self.assertFalse(session.handle_click(self._center(any_card), 16000))
        session.update(5.0, 20000)
        self.assertAlmostEqual(session.total_elapsed_time, 15.0)

    def test_win_evaluated_before_timeout_on_boundary(self) -> None:
        mode = ModeConfig(
            mode_id="tight",
            name="Tight",
            levels=(LevelConfig(pairs=1, time_limit=1.0),),
            timed=True,
        )
        session = GameSession(mode=mode, rng=random.Random(3))
        c1, c2 = session.board.cards

        self.assertTrue(session.handle_click(self._center(c1), 0))
        self.assertTrue(session.handle_click(self._center(c2), 100))

        # Resolve final pair on the exact update where time_remaining hits 0.0
        session.update(1.0, 100 + MISMATCH_DELAY_MS)
        self.assertEqual(session.time_remaining, 0.0)
        self.assertEqual(session.state, GameState.GAME_COMPLETED)

    def test_level_progression_and_restart_behaviors(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(11))

        # next_level() is invalid while PLAYING
        self.assertFalse(session.next_level())

        # Clear level 0 (3 pairs) -> LEVEL_WON
        t = self._clear_current_board(session, start_ms=0)
        self.assertEqual(session.state, GameState.LEVEL_WON)
        self.assertEqual(session.attempts, 3)
        self.assertEqual(session.total_attempts, 3)
        self.assertEqual(session.total_matched_pairs, 3)

        # Advance to level 1 (6 pairs)
        self.assertTrue(session.next_level())
        self.assertEqual(session.level_index, 1)
        self.assertEqual(session.state, GameState.PLAYING)
        self.assertEqual(session.total_pairs, 6)
        self.assertEqual(session.attempts, 0)
        self.assertEqual(session.matched_pairs, 0)
        self.assertEqual(session.time_remaining, 35.0)
        # Cumulative stats preserved
        self.assertEqual(session.total_attempts, 3)
        self.assertEqual(session.total_matched_pairs, 3)

        # Match one pair on level 1, then restart_level()
        c1, c2 = [c for c in session.board.cards if c.value == 1]
        session.handle_click(self._center(c1), t)
        session.handle_click(self._center(c2), t + 10)
        t += 10 + MISMATCH_DELAY_MS
        session.update(1.0, t)
        self.assertEqual(session.attempts, 1)
        self.assertEqual(session.total_attempts, 4)

        session.restart_level()
        self.assertEqual(session.level_index, 1)
        self.assertEqual(session.attempts, 0)
        self.assertEqual(session.matched_pairs, 0)
        self.assertEqual(session.time_remaining, 35.0)
        # Cumulative stats preserved across restart_level
        self.assertEqual(session.total_attempts, 4)
        self.assertEqual(session.total_matched_pairs, 4)

        # Clear remaining levels to reach GAME_COMPLETED
        t = self._clear_current_board(session, start_ms=t + 100)
        self.assertEqual(session.state, GameState.LEVEL_WON)
        self.assertTrue(session.next_level())  # Level 2 (8 pairs)
        t = self._clear_current_board(session, start_ms=t + 100)
        self.assertEqual(session.state, GameState.LEVEL_WON)
        self.assertTrue(session.next_level())  # Level 3 (10 pairs)
        self._clear_current_board(session, start_ms=t + 100)
        self.assertEqual(session.state, GameState.GAME_COMPLETED)
        self.assertFalse(session.next_level())

        # restart_game() resets cumulative stats and returns to level 0
        session.restart_game()
        self.assertEqual(session.level_index, 0)
        self.assertEqual(session.state, GameState.PLAYING)
        self.assertEqual(session.total_attempts, 0)
        self.assertEqual(session.total_matched_pairs, 0)
        self.assertEqual(session.total_elapsed_time, 0.0)

    def test_untimed_mode_and_time_bonus_mode(self) -> None:
        zen = ModeConfig(
            mode_id="zen",
            name="Zen",
            levels=(LevelConfig(pairs=2, time_limit=10),),
            timed=False,
        )
        zen_session = GameSession(mode=zen, rng=random.Random(5))
        self.assertEqual(zen_session.time_remaining, 0.0)
        zen_session.update(999.0, 999000)
        self.assertEqual(zen_session.state, GameState.PLAYING)
        self.assertEqual(zen_session.time_remaining, 0.0)

        attack = ModeConfig(
            mode_id="attack",
            name="Time Attack",
            levels=(LevelConfig(pairs=2, time_limit=10),),
            timed=True,
            time_bonus_per_match=3.0,
        )
        attack_session = GameSession(mode=attack, rng=random.Random(5))
        c1, c2 = [c for c in attack_session.board.cards if c.value == 1]
        attack_session.handle_click(self._center(c1), 0)
        attack_session.handle_click(self._center(c2), 10)
        attack_session.update(1.0, 10 + MISMATCH_DELAY_MS)
        self.assertAlmostEqual(attack_session.time_remaining, 12.0)

    def test_sound_manager_and_board_factory_integration(self) -> None:
        mock_sound = MagicMock()
        factory_calls = []

        def make_board(pairs: int) -> Board:
            factory_calls.append(pairs)
            return Board(num_pairs=pairs, rng=random.Random(99))

        session = GameSession(
            mode=CLASSIC_MODE,
            sound_manager=mock_sound,
            board_factory=make_board,
        )
        self.assertEqual(factory_calls, [3])

        c1, c2 = [c for c in session.board.cards if c.value == 1]
        c3 = next(c for c in session.board.cards if c.value != 1)

        self.assertTrue(session.handle_click(self._center(c1), 0))
        self.assertTrue(session.handle_click(self._center(c2), 10))
        # Locked click should not trigger flip sound
        self.assertFalse(session.handle_click(self._center(c3), 20))
        self.assertEqual(mock_sound.play_flip.call_count, 2)

    def test_negative_dt_is_clamped_across_session_and_board(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(12))
        initial_time = session.time_remaining
        card = session.board.cards[0]

        self.assertTrue(session.handle_click(self._center(card), 0))
        session.update(0.05, 50)
        progress_before = card.flip_progress
        elapsed_before = session.total_elapsed_time
        remaining_before = session.time_remaining

        session.update(-0.5, 100)

        self.assertEqual(session.total_elapsed_time, elapsed_before)
        self.assertEqual(session.time_remaining, remaining_before)
        self.assertLessEqual(session.time_remaining, initial_time)
        self.assertEqual(card.flip_progress, progress_before)
        self.assertGreaterEqual(card.flip_progress, 0.0)

    def test_pause_resume_freezes_timer_elapsed_clicks_and_animations(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(12))
        card = session.board.cards[0]

        self.assertTrue(session.handle_click(self._center(card), 0))
        session.update(0.05, 50)
        time_at_pause = session.time_remaining
        elapsed_at_pause = session.total_elapsed_time
        progress_at_pause = card.flip_progress

        # Pause succeeds from PLAYING; repeated pause returns False
        self.assertTrue(session.pause(100))
        self.assertEqual(session.state, GameState.PAUSED)
        self.assertFalse(session.pause(200))

        # Updates and card clicks are blocked while PAUSED
        other_card = session.board.cards[1]
        self.assertFalse(session.handle_click(self._center(other_card), 500))
        session.update(10.0, 10100)
        self.assertEqual(session.time_remaining, time_at_pause)
        self.assertEqual(session.total_elapsed_time, elapsed_at_pause)
        self.assertEqual(card.flip_progress, progress_at_pause)

        # Resume succeeds from PAUSED; repeated resume returns False
        self.assertTrue(session.resume(10100))
        self.assertEqual(session.state, GameState.PLAYING)
        self.assertFalse(session.resume(10200))

        # Updates resume normally
        session.update(0.1, 10200)
        self.assertAlmostEqual(session.time_remaining, time_at_pause - 0.1)
        self.assertAlmostEqual(session.total_elapsed_time, elapsed_at_pause + 0.1)
        self.assertGreater(card.flip_progress, progress_at_pause)

    def test_pause_preserves_pending_match_and_mismatch_delays(self) -> None:
        # Mismatch delay preservation
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(42))
        c_val1_a, c_val1_b = [c for c in session.board.cards if c.value == 1]
        c_val2 = next(c for c in session.board.cards if c.value == 2)

        session.handle_click(self._center(c_val1_a), 0)
        session.handle_click(self._center(c_val2), 100)
        session.update(0.2, 300)

        self.assertTrue(session.pause(400))
        # Resume 3000ms later
        self.assertTrue(session.resume(3400))
        # Before shifted deadline (100 + 800 + 3000 = 3900): still locked
        session.update(0.05, 3899)
        self.assertTrue(session.board.is_locked)
        self.assertEqual(session.attempts, 0)
        # At shifted deadline: resolves mismatch
        session.update(0.05, 3900)
        self.assertFalse(session.board.is_locked)
        self.assertEqual(session.attempts, 1)

        # Finish reverse flip animations, then test match delay preservation
        session.update(0.25, 4200)
        session.handle_click(self._center(c_val1_a), 4300)
        session.handle_click(self._center(c_val1_b), 4400)
        self.assertTrue(session.pause(4500))
        self.assertTrue(session.resume(6500))  # +2000ms paused
        # Shifted deadline = 4400 + 800 + 2000 = 7200
        session.update(0.05, 7199)
        self.assertTrue(session.board.is_locked)
        self.assertEqual(session.matched_pairs, 0)
        session.update(0.05, 7200)
        self.assertFalse(session.board.is_locked)
        self.assertEqual(session.matched_pairs, 1)

    def test_toggle_pause_invalid_states_and_restart_after_pause(self) -> None:
        session = GameSession(mode=CLASSIC_MODE, rng=random.Random(5))
        # Resume invalid while PLAYING
        self.assertFalse(session.resume(100))

        # toggle_pause switches PLAYING <-> PAUSED
        self.assertTrue(session.toggle_pause(100))
        self.assertEqual(session.state, GameState.PAUSED)
        self.assertTrue(session.toggle_pause(500))
        self.assertEqual(session.state, GameState.PLAYING)

        # Restart after pausing clears pause state cleanly
        self.assertTrue(session.pause(600))
        session.restart_game()
        self.assertEqual(session.state, GameState.PLAYING)
        self.assertIsNone(session._paused_at_ms)

        # Pause/resume/toggle_pause invalid in LEVEL_WON, GAME_OVER, GAME_COMPLETED
        for non_playable in (
            GameState.LEVEL_WON,
            GameState.GAME_OVER,
            GameState.GAME_COMPLETED,
        ):
            session.state = non_playable
            self.assertFalse(session.pause(1000))
            self.assertFalse(session.resume(1000))
            self.assertFalse(session.toggle_pause(1000))
            self.assertEqual(session.state, non_playable)


if __name__ == "__main__":
    unittest.main()
