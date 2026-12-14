"""Unit tests for SoundManager."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from src.audio.sound_manager import SoundManager
from src.config import FLIP_SOUND_PATH
from src.core.resource_manager import ResourceManager


class TestSoundManager(unittest.TestCase):
    """Verify preloading, volume clamping, muting, and playback."""

    def setUp(self) -> None:
        self.rm = ResourceManager()
        self.sm = SoundManager(resource_manager=self.rm, volume=0.75)

    def tearDown(self) -> None:
        self.rm.clear_cache()

    def test_flip_sound_preloaded(self) -> None:
        self.assertTrue(self.sm.has_sound("flip"))
        self.assertTrue(self.sm.play_flip())

    def test_volume_clamping(self) -> None:
        self.sm.set_volume(5.0)
        self.assertEqual(self.sm.volume, 1.0)
        self.sm.set_volume(-0.5)
        self.assertEqual(self.sm.volume, 0.0)

    def test_mute_blocks_playback_and_toggle_restores(self) -> None:
        self.assertFalse(self.sm.muted)
        self.assertTrue(self.sm.toggle_mute())
        self.assertTrue(self.sm.muted)
        self.assertFalse(self.sm.play_flip())

        self.assertFalse(self.sm.toggle_mute())
        self.assertFalse(self.sm.muted)
        self.assertTrue(self.sm.play("flip"))

    def test_play_unknown_sound_returns_false(self) -> None:
        self.assertFalse(self.sm.play("unknown_effect"))

    def test_register_additional_sound(self) -> None:
        loaded = self.sm.register_sound("custom_flip", FLIP_SOUND_PATH)
        self.assertTrue(loaded)
        self.assertTrue(self.sm.play("custom_flip"))

    def test_mute_unmute_restores_configured_volume_on_sound(self) -> None:
        sound = self.rm.load_sound(FLIP_SOUND_PATH)
        self.assertIsNotNone(sound)
        self.assertAlmostEqual(sound.get_volume(), 0.75, places=2)

        self.sm.set_muted(True)
        self.assertEqual(sound.get_volume(), 0.0)

        self.sm.set_muted(False)
        self.assertAlmostEqual(sound.get_volume(), 0.75, places=2)


if __name__ == "__main__":
    unittest.main()
