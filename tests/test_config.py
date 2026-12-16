"""Tests for central configuration and preserved assets."""

import unittest

from src.config import (
    APP_TITLE,
    CARD_GAP,
    CARD_HEIGHT,
    CARD_WIDTH,
    CLASSIC_LEVELS,
    FLIP_SOUND_PATH,
    FPS,
    HUD_HEIGHT,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    ROOT_DIR,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)


class TestConfig(unittest.TestCase):
    """Verify core configuration values and preserved project assets."""

    def test_window_and_fps(self) -> None:
        self.assertEqual(APP_TITLE, "Memory Match Pro")
        self.assertEqual(WINDOW_WIDTH, 1280)
        self.assertEqual(WINDOW_HEIGHT, 800)
        self.assertEqual(MIN_WINDOW_WIDTH, 800)
        self.assertEqual(MIN_WINDOW_HEIGHT, 600)
        self.assertGreater(HUD_HEIGHT, 0)
        self.assertEqual(FPS, 60)

    def test_card_defaults(self) -> None:
        self.assertEqual(CARD_WIDTH, 100)
        self.assertEqual(CARD_HEIGHT, 140)
        self.assertEqual(CARD_GAP, 20)

    def test_classic_levels_match_original(self) -> None:
        self.assertEqual(len(CLASSIC_LEVELS), 4)
        self.assertEqual(
            [(lvl.pairs, lvl.time_limit) for lvl in CLASSIC_LEVELS],
            [(3, 15), (6, 35), (8, 60), (10, 120)],
        )

    def test_preserved_assets_exist(self) -> None:
        self.assertTrue((ROOT_DIR / "game.py").is_file())
        self.assertTrue(FLIP_SOUND_PATH.is_file())


if __name__ == "__main__":
    unittest.main()
