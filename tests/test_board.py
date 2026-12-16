"""Unit tests for Board entity."""

import os
import random
import unittest
from collections import Counter

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.config import CLASSIC_LEVELS, MISMATCH_DELAY_MS, WINDOW_HEIGHT, WINDOW_WIDTH
from src.core.resource_manager import ResourceManager
from src.entities.board import Board


class TestBoard(unittest.TestCase):
    """Verify Board layout, pair generation, matching, locking, and reset."""

    def setUp(self) -> None:
        self.rm = ResourceManager()

    def tearDown(self) -> None:
        self.rm.clear_cache()

    @staticmethod
    def _card_center(card) -> tuple[int, int]:
        return (card.x + card.width // 2, card.y + card.height // 2)

    def test_invalid_pair_count_raises(self) -> None:
        with self.assertRaises(ValueError):
            Board(num_pairs=0)
        with self.assertRaises(ValueError):
            Board(num_pairs=-3)

        board = Board(num_pairs=3, rng=random.Random(1))
        with self.assertRaises(ValueError):
            board.reset(0)

    def test_classic_levels_pair_counts_and_layout_bounds(self) -> None:
        for level in CLASSIC_LEVELS:
            with self.subTest(pairs=level.pairs):
                board = Board(num_pairs=level.pairs, rng=random.Random(42))
                self.assertEqual(len(board.cards), level.pairs * 2)

                counts = Counter(card.value for card in board.cards)
                self.assertEqual(len(counts), level.pairs)
                self.assertTrue(all(v == 2 for v in counts.values()))

                rects = [pygame.Rect(c.x, c.y, c.width, c.height) for c in board.cards]
                for idx, rect in enumerate(rects):
                    # Within board boundaries
                    self.assertGreaterEqual(rect.left, 0)
                    self.assertGreaterEqual(rect.top, 0)
                    self.assertLessEqual(rect.right, WINDOW_WIDTH)
                    self.assertLessEqual(rect.bottom, WINDOW_HEIGHT)

                    # No overlap with any other card
                    for other_idx, other in enumerate(rects):
                        if idx != other_idx:
                            self.assertFalse(rect.colliderect(other))

                # Verify grid is centered horizontally and vertically
                min_x = min(r.left for r in rects)
                max_x = max(r.right for r in rects)
                min_y = min(r.top for r in rects)
                max_y = max(r.bottom for r in rects)
                self.assertAlmostEqual(min_x, WINDOW_WIDTH - max_x, delta=1)
                self.assertAlmostEqual(min_y, WINDOW_HEIGHT - max_y, delta=1)

    def test_matching_pair_and_input_locking(self) -> None:
        board = Board(num_pairs=3, rng=random.Random(10))
        pair_cards = [c for c in board.cards if c.value == 1]
        other_card = next(c for c in board.cards if c.value != 1)

        self.assertTrue(board.handle_click(self._card_center(pair_cards[0]), 1000))
        self.assertFalse(board.is_locked)
        # Clicking the same card again while animating/flipped is ignored
        self.assertFalse(board.handle_click(self._card_center(pair_cards[0]), 1050))

        # Selecting second card locks input
        self.assertTrue(board.handle_click(self._card_center(pair_cards[1]), 1100))
        self.assertTrue(board.is_locked)
        self.assertFalse(board.handle_click(self._card_center(other_card), 1200))

        # Before delay boundary: still locked, cards still visible
        res_before = board.update(0.2, 1100 + MISMATCH_DELAY_MS - 1)
        self.assertIsNone(res_before)
        self.assertTrue(board.is_locked)
        self.assertTrue(pair_cards[0].visible)

        # Exactly at delay boundary (>=): resolves match, hides cards, unlocks input
        res_at = board.update(0.05, 1100 + MISMATCH_DELAY_MS)
        self.assertTrue(res_at)
        self.assertFalse(board.is_locked)
        self.assertTrue(pair_cards[0].matched)
        self.assertTrue(pair_cards[1].matched)
        self.assertFalse(pair_cards[0].visible)
        self.assertFalse(pair_cards[1].visible)

    def test_mismatching_pair_flips_back(self) -> None:
        board = Board(num_pairs=3, rng=random.Random(10))
        c1 = next(c for c in board.cards if c.value == 1)
        c2 = next(c for c in board.cards if c.value == 2)

        self.assertTrue(board.handle_click(self._card_center(c1), 100))
        self.assertTrue(board.handle_click(self._card_center(c2), 200))
        self.assertTrue(board.is_locked)

        # Advance enough for forward flip animations to complete before delay expires
        board.update(0.25, 450)
        self.assertTrue(c1.flipped)
        self.assertTrue(c2.flipped)

        # Resolve mismatch at boundary
        res = board.update(0.05, 200 + MISMATCH_DELAY_MS)
        self.assertFalse(res)
        self.assertFalse(board.is_locked)
        self.assertTrue(c1.animating)
        self.assertTrue(c2.animating)

        # Complete reverse flip animations
        board.update(0.25, 1250)
        self.assertFalse(c1.flipped)
        self.assertFalse(c2.flipped)
        self.assertTrue(c1.visible)
        self.assertTrue(c2.visible)

    def test_board_cleared_and_reset_retains_pair_count(self) -> None:
        board = Board(num_pairs=2, rng=random.Random(5))
        t = 0
        for value in (1, 2):
            c1, c2 = [c for c in board.cards if c.value == value]
            self.assertTrue(board.handle_click(self._card_center(c1), t))
            self.assertTrue(board.handle_click(self._card_center(c2), t + 10))
            t += 10 + MISMATCH_DELAY_MS
            self.assertTrue(board.update(0.2, t))

        self.assertTrue(board.is_cleared)

        # Reset without argument retains num_pairs=2
        board.reset()
        self.assertEqual(board.num_pairs, 2)
        self.assertEqual(len(board.cards), 4)
        self.assertFalse(board.is_cleared)
        self.assertFalse(board.is_locked)
        self.assertTrue(all(c.visible and not c.flipped and not c.matched for c in board.cards))

        # Reset with new pair count updates board
        board.reset(num_pairs=6)
        self.assertEqual(board.num_pairs, 6)
        self.assertEqual(len(board.cards), 12)

    def test_draw_board_on_offscreen_surface(self) -> None:
        board = Board(num_pairs=3, rng=random.Random(7))
        surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        board.draw(surface, self.rm)

    def test_responsive_layout_with_hud_margin_and_resize(self) -> None:
        for width, height in ((1280, 800), (800, 600)):
            for level in CLASSIC_LEVELS:
                with self.subTest(size=(width, height), pairs=level.pairs):
                    board = Board(
                        num_pairs=level.pairs,
                        board_width=width,
                        board_height=height,
                        top_margin=104,
                        bottom_margin=28,
                        side_margin=36,
                        rng=random.Random(42),
                    )
                    rects = [pygame.Rect(c.x, c.y, c.width, c.height) for c in board.cards]
                    for i, rect in enumerate(rects):
                        self.assertGreaterEqual(rect.top, 104)
                        self.assertLessEqual(rect.bottom, height - 28)
                        self.assertGreaterEqual(rect.left, 36)
                        self.assertLessEqual(rect.right, width - 36)
                        for j, other in enumerate(rects):
                            if i != j:
                                self.assertFalse(rect.colliderect(other))

                    # Verify dynamic resize updates existing cards cleanly
                    board.update_layout(960, 640)
                    for card in board.cards:
                        self.assertGreaterEqual(card.y, 104)
                        self.assertLessEqual(card.y + card.height, 640 - 28)

    def test_shift_delay_when_locked_and_unlocked(self) -> None:
        board = Board(num_pairs=3, rng=random.Random(10))

        # No-op when no delay is pending
        board.shift_delay(500)
        self.assertIsNone(board._delay_until_ms)

        c1, c2 = [c for c in board.cards if c.value == 1]
        board.handle_click(self._card_center(c1), 100)
        board.handle_click(self._card_center(c2), 200)
        original_deadline = 200 + MISMATCH_DELAY_MS
        self.assertEqual(board._delay_until_ms, original_deadline)

        # Negative and zero deltas are ignored
        board.shift_delay(-300)
        board.shift_delay(0)
        self.assertEqual(board._delay_until_ms, original_deadline)

        # Positive delta shifts deadline forward
        board.shift_delay(1500)
        self.assertEqual(board._delay_until_ms, original_deadline + 1500)
        self.assertIsNone(board.update(0.2, original_deadline + 1499))
        self.assertTrue(board.update(0.05, original_deadline + 1500))


if __name__ == "__main__":
    unittest.main()
