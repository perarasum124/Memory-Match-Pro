"""Gameplay session coordinator managing levels, timers, attempts, and win/loss state."""

import random
from enum import Enum, auto
from typing import Callable, Optional, Tuple

from src.audio.sound_manager import SoundManager
from src.config import LevelConfig
from src.entities.board import Board
from src.gameplay.modes import CLASSIC_MODE, ModeConfig


class GameState(Enum):
    """High-level states for an active gameplay session."""

    PLAYING = auto()
    LEVEL_WON = auto()
    GAME_OVER = auto()
    GAME_COMPLETED = auto()


class GameSession:
    """Coordinates Board progression, timer countdown, attempts, and audio cues."""

    def __init__(
        self,
        mode: ModeConfig = CLASSIC_MODE,
        sound_manager: Optional[SoundManager] = None,
        rng: Optional[random.Random] = None,
        board_factory: Optional[Callable[[int], Board]] = None,
    ) -> None:
        self.mode = mode
        self._sound_manager = sound_manager
        self._rng = rng
        self._board_factory = board_factory

        self.level_index: int = 0
        self.state: GameState = GameState.PLAYING
        self.time_remaining: float = 0.0

        # Per-level statistics
        self.total_pairs: int = 0
        self.matched_pairs: int = 0
        self.attempts: int = 0

        # Cumulative session statistics
        self.total_attempts: int = 0
        self.total_matched_pairs: int = 0
        self.total_elapsed_time: float = 0.0

        self.board: Board
        self.start_level(0)

    @property
    def current_level(self) -> LevelConfig:
        """Return the configuration for the active level."""
        return self.mode.levels[self.level_index]

    @property
    def total_levels(self) -> int:
        """Return the number of levels in the active mode."""
        return len(self.mode.levels)

    @property
    def remaining_pairs(self) -> int:
        """Return the number of unmatched pairs remaining in the current level."""
        return self.total_pairs - self.matched_pairs

    def _create_board(self, num_pairs: int) -> Board:
        if self._board_factory is not None:
            return self._board_factory(num_pairs)
        return Board(num_pairs=num_pairs, rng=self._rng)

    def start_level(self, index: int) -> None:
        """Initialize or reset gameplay for the specified zero-based level index."""
        if not 0 <= index < len(self.mode.levels):
            raise IndexError(
                f"Level index {index} out of range (0..{len(self.mode.levels) - 1})."
            )

        self.level_index = index
        level = self.mode.levels[index]

        self.total_pairs = level.pairs
        self.matched_pairs = 0
        self.attempts = 0
        self.time_remaining = float(level.time_limit) if self.mode.timed else 0.0
        self.state = GameState.PLAYING
        self.board = self._create_board(level.pairs)

    def restart_level(self) -> None:
        """Reset the current level's board, timer, and per-level statistics."""
        self.start_level(self.level_index)

    def restart_game(self) -> None:
        """Reset all cumulative statistics and restart from the first level."""
        self.total_attempts = 0
        self.total_matched_pairs = 0
        self.total_elapsed_time = 0.0
        self.start_level(0)

    def next_level(self) -> bool:
        """Advance to the next level if currently in LEVEL_WON state."""
        if self.state != GameState.LEVEL_WON:
            return False
        if self.level_index + 1 >= len(self.mode.levels):
            return False

        self.start_level(self.level_index + 1)
        return True

    def handle_click(self, pos: Tuple[int, int], current_time_ms: int) -> bool:
        """Forward a click to the board while PLAYING and play flip audio if flipped."""
        if self.state != GameState.PLAYING:
            return False

        flipped = self.board.handle_click(pos, current_time_ms)
        if flipped and self._sound_manager is not None:
            self._sound_manager.play_flip()
        return flipped

    def update(self, dt: float, current_time_ms: int) -> None:
        """Advance elapsed time, countdown timer, board state, and win/loss rules."""
        if self.state != GameState.PLAYING:
            return

        elapsed_dt = max(0.0, dt)
        self.total_elapsed_time += elapsed_dt

        if self.mode.timed:
            self.time_remaining = max(0.0, self.time_remaining - elapsed_dt)

        resolution = self.board.update(elapsed_dt, current_time_ms)

        if resolution is True:
            self.attempts += 1
            self.total_attempts += 1
            self.matched_pairs += 1
            self.total_matched_pairs += 1
            if self.mode.timed and self.mode.time_bonus_per_match > 0:
                self.time_remaining += self.mode.time_bonus_per_match
        elif resolution is False:
            self.attempts += 1
            self.total_attempts += 1

        if self.board.is_cleared:
            if self.level_index >= len(self.mode.levels) - 1:
                self.state = GameState.GAME_COMPLETED
            else:
                self.state = GameState.LEVEL_WON
        elif self.mode.timed and self.time_remaining <= 0.0:
            self.state = GameState.GAME_OVER
