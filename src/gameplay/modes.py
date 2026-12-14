"""Game mode definitions and presets."""

from dataclasses import dataclass
from typing import Tuple

from src.config import CLASSIC_LEVELS, LevelConfig


@dataclass(frozen=True)
class ModeConfig:
    """Configuration describing a playable game mode."""

    mode_id: str
    name: str
    levels: Tuple[LevelConfig, ...]
    timed: bool = True
    time_bonus_per_match: float = 0.0

    def __post_init__(self) -> None:
        if not self.levels:
            raise ValueError("ModeConfig.levels must contain at least one level.")
        if self.time_bonus_per_match < 0:
            raise ValueError("time_bonus_per_match cannot be negative.")


CLASSIC_MODE = ModeConfig(
    mode_id="classic",
    name="Classic",
    levels=CLASSIC_LEVELS,
    timed=True,
    time_bonus_per_match=0.0,
)
