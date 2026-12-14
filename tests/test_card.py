"""Unit tests for Card entity."""

import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.core.resource_manager import ResourceManager
from src.entities.card import Card


class TestCard(unittest.TestCase):
    """Verify Card state transitions, animations, hit-testing, and rendering."""

    def setUp(self) -> None:
        self.rm = ResourceManager()
        self.card = Card(x=50, y=80, value=7, flip_duration=0.2)

    def tearDown(self) -> None:
        self.rm.clear_cache()

    def test_initial_state(self) -> None:
        self.assertFalse(self.card.flipped)
        self.assertFalse(self.card.matched)
        self.assertTrue(self.card.visible)
        self.assertFalse(self.card.animating)
        self.assertTrue(self.card.can_flip())

    def test_invalid_flip_duration_raises(self) -> None:
        with self.assertRaises(ValueError):
            Card(x=0, y=0, value=1, flip_duration=0)

    def test_forward_and_reverse_flip_animation(self) -> None:
        # Start face-down -> face-up flip
        self.assertTrue(self.card.start_flip())
        self.assertTrue(self.card.animating)
        self.assertFalse(self.card.can_flip())
        self.assertFalse(self.card.start_flip())  # Blocked while animating

        # Before midpoint: still showing back
        self.card.update(0.05)  # progress = 0.25
        self.assertFalse(self.card._is_showing_front())
        self.assertFalse(self.card.flipped)

        # Past midpoint: switches to front face
        self.card.update(0.06)  # progress = 0.55
        self.assertTrue(self.card._is_showing_front())

        # Complete forward flip
        self.card.update(0.10)  # progress >= 1.0
        self.assertFalse(self.card.animating)
        self.assertTrue(self.card.flipped)
        self.assertFalse(self.card.can_flip())

        # Start reverse flip (face-up -> face-down)
        self.assertTrue(self.card.start_flip())
        self.card.update(0.05)  # progress = 0.25 -> still front
        self.assertTrue(self.card._is_showing_front())

        self.card.update(0.06)  # progress = 0.55 -> switches to back
        self.assertFalse(self.card._is_showing_front())

        self.card.update(0.10)  # completes reverse flip
        self.assertFalse(self.card.animating)
        self.assertFalse(self.card.flipped)
        self.assertTrue(self.card.can_flip())

    def test_contains_point(self) -> None:
        self.assertTrue(self.card.contains_point((50, 80)))
        self.assertTrue(self.card.contains_point((100, 150)))
        self.assertFalse(self.card.contains_point((49, 80)))
        self.assertFalse(self.card.contains_point((200, 300)))

    def test_mark_matched_hides_card(self) -> None:
        self.card.mark_matched()
        self.assertTrue(self.card.matched)
        self.assertFalse(self.card.visible)
        self.assertFalse(self.card.can_flip())

    def test_draw_on_offscreen_surface(self) -> None:
        surface = pygame.Surface((300, 300))
        front_font = self.rm.get_font(44)
        back_font = self.rm.get_font(60)

        # Face-down draw
        self.card.draw(surface, front_font, back_font)

        # Mid-animation draw
        self.card.start_flip()
        self.card.update(0.1)
        self.card.draw(surface, front_font, back_font)

        # Face-up draw
        self.card.update(0.2)
        self.card.draw(surface, front_font, back_font)

        # Matched/hidden draw (no-op)
        self.card.mark_matched()
        self.card.draw(surface, front_font, back_font)

    def test_rendered_width_across_flip_progress(self) -> None:
        surface = pygame.Surface((300, 300))
        front_font = self.rm.get_font(44)
        back_font = self.rm.get_font(60)

        expected_widths = [
            (0.0, 100),
            (0.25, 50),
            (0.5, 10),
            (0.75, 50),
            (1.0, 100),
        ]

        self.card.animating = True
        for progress, expected_width in expected_widths:
            with self.subTest(progress=progress):
                self.card.flip_progress = progress
                with patch("pygame.draw.rect", wraps=pygame.draw.rect) as mock_rect:
                    self.card.draw(surface, front_font, back_font)
                drawn_rect = mock_rect.call_args_list[0].args[2]
                self.assertEqual(drawn_rect.width, expected_width)
                self.assertEqual(
                    drawn_rect.x,
                    self.card.x + (self.card.width - expected_width) // 2,
                )


if __name__ == "__main__":
    unittest.main()
