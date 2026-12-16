"""Headless unit tests for Button, MainMenuScene, and GameplayScene."""

import os
import random
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.config import (
    CLASSIC_LEVELS,
    HUD_HEIGHT,
    MISMATCH_DELAY_MS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from src.core.resource_manager import ResourceManager
from src.core.scene_manager import SceneManager
from src.gameplay.modes import CLASSIC_MODE
from src.gameplay.session import GameSession, GameState
from src.scenes.gameplay_scene import GameplayScene
from src.scenes.main_menu_scene import MainMenuScene
from src.ui.components.button import Button


class TestButton(unittest.TestCase):
    """Verify Button hover, click detection, and rendering."""

    def setUp(self) -> None:
        self.rm = ResourceManager()
        self.button = Button(pygame.Rect(100, 100, 200, 50), "Click Me")

    def tearDown(self) -> None:
        self.rm.clear_cache()

    def test_hover_and_click_behavior(self) -> None:
        self.assertFalse(self.button.hovered)

        self.assertFalse(
            self.button.handle_event(
                pygame.event.Event(pygame.MOUSEMOTION, pos=(150, 125))
            )
        )
        self.assertTrue(self.button.hovered)

        self.assertFalse(
            self.button.handle_event(
                pygame.event.Event(pygame.MOUSEMOTION, pos=(10, 10))
            )
        )
        self.assertFalse(self.button.hovered)

        # Left click inside triggers True; outside or right-click returns False
        self.assertTrue(
            self.button.handle_event(
                pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(150, 125))
            )
        )
        self.assertFalse(
            self.button.handle_event(
                pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3, pos=(150, 125))
            )
        )
        self.assertFalse(
            self.button.handle_event(
                pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(10, 10))
            )
        )

    def test_draw_button(self) -> None:
        surface = pygame.Surface((400, 300))
        font = self.rm.get_font(28)
        self.button.draw(surface, font)
        self.button.hovered = True
        self.button.draw(surface, font)


class TestMainMenuScene(unittest.TestCase):
    """Verify MainMenuScene button actions, keyboard shortcuts, and rendering."""

    def setUp(self) -> None:
        self.rm = ResourceManager()
        self.sound = MagicMock()
        self.menu = MainMenuScene(resource_manager=self.rm, sound_manager=self.sound)
        self.manager = SceneManager(self.menu)

    def tearDown(self) -> None:
        self.rm.clear_cache()

    def test_start_button_transitions_to_fresh_gameplay_scene(self) -> None:
        click_start = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=self.menu.start_button.rect.center
        )
        self.manager.handle_event(click_start)
        self.assertTrue(self.manager.has_pending_transition)
        self.manager.apply_pending_transition()

        self.assertIsInstance(self.manager.active_scene, GameplayScene)
        self.assertIs(self.manager.active_scene.resource_manager, self.rm)
        self.assertIs(self.manager.active_scene.sound_manager, self.sound)

    def test_quit_button_requests_quit(self) -> None:
        click_quit = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=self.menu.quit_button.rect.center
        )
        self.manager.handle_event(click_quit)
        self.assertTrue(self.manager.should_quit)

    def test_keyboard_shortcuts_enter_space_and_escape(self) -> None:
        for key in (pygame.K_RETURN, pygame.K_SPACE):
            with self.subTest(key=key):
                menu = MainMenuScene(resource_manager=self.rm)
                manager = SceneManager(menu)
                manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=key))
                self.assertTrue(manager.has_pending_transition)
                manager.apply_pending_transition()
                self.assertIsInstance(manager.active_scene, GameplayScene)

        esc_menu = MainMenuScene(resource_manager=self.rm)
        esc_manager = SceneManager(esc_menu)
        esc_manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertTrue(esc_manager.should_quit)

    def test_draw_main_menu(self) -> None:
        surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.menu.draw(surface)


class TestGameplayScene(unittest.TestCase):
    """Verify GameplayScene input forwarding, progression, restarts, and rendering."""

    def setUp(self) -> None:
        self.rm = ResourceManager()
        self.sound = MagicMock()
        self.session = GameSession(
            mode=CLASSIC_MODE,
            sound_manager=self.sound,
            rng=random.Random(42),
        )
        self.scene = GameplayScene(
            resource_manager=self.rm,
            sound_manager=self.sound,
            session=self.session,
        )
        self.manager = SceneManager(self.scene)

    def tearDown(self) -> None:
        self.rm.clear_cache()

    @staticmethod
    def _center(card) -> tuple[int, int]:
        return (card.x + card.width // 2, card.y + card.height // 2)

    def test_click_forwarding_to_session(self) -> None:
        card = self.session.board.cards[0]
        event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN, button=1, pos=self._center(card)
        )
        with patch("pygame.time.get_ticks", return_value=250):
            self.manager.handle_event(event)

        self.assertTrue(card.animating)
        self.sound.play_flip.assert_called_once()

    def test_level_progression_and_escape_to_menu(self) -> None:
        # Clear level 0 deterministically
        t = 0
        for value in range(1, self.session.total_pairs + 1):
            c1, c2 = [c for c in self.session.board.cards if c.value == value]
            with patch("pygame.time.get_ticks", return_value=t):
                self.manager.handle_event(
                    pygame.event.Event(
                        pygame.MOUSEBUTTONDOWN, button=1, pos=self._center(c1)
                    )
                )
            with patch("pygame.time.get_ticks", return_value=t + 10):
                self.manager.handle_event(
                    pygame.event.Event(
                        pygame.MOUSEBUTTONDOWN, button=1, pos=self._center(c2)
                    )
                )
            t += 10 + MISMATCH_DELAY_MS
            self.manager.update(0.2, t)

        self.assertEqual(self.session.state, GameState.LEVEL_WON)

        # Any non-Escape key advances to level 1
        self.manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.assertEqual(self.session.level_index, 1)
        self.assertEqual(self.session.state, GameState.PLAYING)

        # Escape returns to MainMenuScene
        self.manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertTrue(self.manager.has_pending_transition)
        self.manager.apply_pending_transition()
        self.assertIsInstance(self.manager.active_scene, MainMenuScene)

    def test_restart_on_game_over_and_completed(self) -> None:
        # Force GAME_OVER via timer expiry
        self.manager.update(15.0, 15000)
        self.assertEqual(self.session.state, GameState.GAME_OVER)

        self.manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        self.assertEqual(self.session.state, GameState.PLAYING)
        self.assertEqual(self.session.level_index, 0)

        # Force GAME_COMPLETED and verify restart
        self.session.state = GameState.GAME_COMPLETED
        self.manager.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        self.assertEqual(self.session.state, GameState.PLAYING)
        self.assertEqual(self.session.level_index, 0)

    def test_draw_all_game_states(self) -> None:
        surface = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        for state in (
            GameState.PLAYING,
            GameState.LEVEL_WON,
            GameState.GAME_OVER,
            GameState.GAME_COMPLETED,
        ):
            with self.subTest(state=state):
                self.session.state = state
                self.scene.draw(surface)

    def test_hud_and_cards_never_overlap_across_classic_levels_and_resize(self) -> None:
        hud_rect = pygame.Rect(0, 0, WINDOW_WIDTH, HUD_HEIGHT)
        for level_idx, level in enumerate(CLASSIC_LEVELS):
            with self.subTest(level=level_idx + 1, pairs=level.pairs):
                self.session.start_level(level_idx)
                self.scene.on_resize(WINDOW_WIDTH, WINDOW_HEIGHT)
                for card in self.session.board.cards:
                    card_rect = pygame.Rect(card.x, card.y, card.width, card.height)
                    self.assertFalse(card_rect.colliderect(hud_rect))
                    self.assertGreaterEqual(card_rect.top, HUD_HEIGHT)
                    self.assertLessEqual(card_rect.bottom, WINDOW_HEIGHT)

                # Also verify minimum window size 800x600
                self.scene.on_resize(800, 600)
                small_hud = pygame.Rect(0, 0, 800, HUD_HEIGHT)
                for card in self.session.board.cards:
                    card_rect = pygame.Rect(card.x, card.y, card.width, card.height)
                    self.assertFalse(card_rect.colliderect(small_hud))
                    self.assertLessEqual(card_rect.right, 800)
                    self.assertLessEqual(card_rect.bottom, 600)


if __name__ == "__main__":
    unittest.main()
