"""Central configuration and constants for Memory Match Pro."""

from dataclasses import dataclass
from pathlib import Path

# Project paths
ROOT_DIR: Path = Path(__file__).resolve().parent.parent
SOUND_DIR: Path = ROOT_DIR / "sound"
ASSETS_DIR: Path = ROOT_DIR / "assets"
DATA_DIR: Path = ROOT_DIR / "data"
DB_PATH: Path = DATA_DIR / "memory_match.db"

# Preserved existing sound asset
FLIP_SOUND_PATH: Path = SOUND_DIR / "flip.mp3"

# Display settings
APP_TITLE: str = "Memory Match Pro"
WINDOW_WIDTH: int = 1280
WINDOW_HEIGHT: int = 800
MIN_WINDOW_WIDTH: int = 800
MIN_WINDOW_HEIGHT: int = 600
HUD_HEIGHT: int = 88
FPS: int = 60

# Card layout defaults (matching original game baseline)
CARD_WIDTH: int = 100
CARD_HEIGHT: int = 140
CARD_GAP: int = 20
MISMATCH_DELAY_MS: int = 800


@dataclass(frozen=True)
class LevelConfig:
    """Configuration for a single Classic mode level."""

    pairs: int
    time_limit: int


CLASSIC_LEVELS: tuple[LevelConfig, ...] = (
    LevelConfig(pairs=3, time_limit=15),
    LevelConfig(pairs=6, time_limit=35),
    LevelConfig(pairs=8, time_limit=60),
    LevelConfig(pairs=10, time_limit=120),
)
