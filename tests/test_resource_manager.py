"""Unit tests for ResourceManager."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.config import FLIP_SOUND_PATH
from src.core.resource_manager import ResourceManager


class TestResourceManager(unittest.TestCase):
    """Verify font, image, and sound caching and error handling."""

    def setUp(self) -> None:
        self.rm = ResourceManager()

    def tearDown(self) -> None:
        self.rm.clear_cache()

    def test_get_font_caches_instance(self) -> None:
        font1 = self.rm.get_font(24)
        font2 = self.rm.get_font(24)
        font_bold = self.rm.get_font(24, bold=True)
        self.assertIs(font1, font2)
        self.assertIsNot(font1, font_bold)

    def test_get_font_invalid_size_raises(self) -> None:
        with self.assertRaises(ValueError):
            self.rm.get_font(0)
        with self.assertRaises(ValueError):
            self.rm.get_font(-12)

    def test_load_image_caches_and_missing_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            self.rm.load_image("nonexistent_image.png")

        with tempfile.TemporaryDirectory() as tmp_dir:
            img_path = Path(tmp_dir) / "sample.png"
            surf = pygame.Surface((16, 16))
            pygame.image.save(surf, str(img_path))

            loaded1 = self.rm.load_image(img_path)
            loaded2 = self.rm.load_image(img_path)
            self.assertIs(loaded1, loaded2)
            self.assertEqual(loaded1.get_size(), (16, 16))

    def test_load_sound_caches_flip_mp3(self) -> None:
        sound1 = self.rm.load_sound(FLIP_SOUND_PATH)
        sound2 = self.rm.load_sound(FLIP_SOUND_PATH)
        self.assertIsNotNone(sound1)
        self.assertIs(sound1, sound2)

    def test_load_sound_missing_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            self.rm.load_sound("missing_sound.mp3")

    def test_load_sound_returns_none_on_mixer_init_failure(self) -> None:
        with patch("pygame.mixer.get_init", return_value=None), patch(
            "pygame.mixer.init", side_effect=pygame.error("audio device unavailable")
        ):
            result = self.rm.load_sound(FLIP_SOUND_PATH)
        self.assertIsNone(result)

    def test_load_sound_returns_none_on_sound_load_failure(self) -> None:
        with patch("pygame.mixer.get_init", return_value=(44100, -16, 2)), patch(
            "pygame.mixer.Sound", side_effect=pygame.error("corrupt audio")
        ):
            result = self.rm.load_sound(FLIP_SOUND_PATH)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
