"""Headless unit tests for GameApp and main entry point."""

import os
import unittest
from typing import List
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import main as app_entry
from src.config import (
    APP_TITLE,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from src.core.app import GameApp
from src.scenes.base_scene import BaseScene
from src.scenes.main_menu_scene import MainMenuScene


class _SpyScene(BaseScene):
    """Test scene that records events, updates, and draws."""

    def __init__(self, name: str, log: List[str], **kwargs) -> None:
        super().__init__(**kwargs)
        self.name = name
        self.log = log
        self.next_scene: BaseScene | None = None

    def handle_event(self, event: pygame.event.Event) -> None:
        self.log.append(f"{self.name}:event:{event.type}")
        if self.next_scene is not None and self.scene_manager is not None:
            self.scene_manager.change_scene(self.next_scene)

    def update(self, dt: float, current_time_ms: int) -> None:
        self.log.append(f"{self.name}:update")

    def draw(self, surface: pygame.Surface) -> None:
        self.log.append(f"{self.name}:draw")


class TestGameApp(unittest.TestCase):
    """Verify GameApp initialization, main loop, transitions, and shutdown."""

    def test_app_initialization_window_clock_and_menu(self) -> None:
        app = GameApp()
        try:
            self.assertTrue(app.running)
            self.assertEqual(app.screen.get_size(), (WINDOW_WIDTH, WINDOW_HEIGHT))
            self.assertEqual(pygame.display.get_caption()[0], APP_TITLE)
            self.assertIsInstance(app.clock, pygame.time.Clock)
            self.assertIsInstance(app.scene_manager.active_scene, MainMenuScene)
            self.assertIs(
                app.scene_manager.active_scene.resource_manager, app.resource_manager
            )
            self.assertIs(app.scene_manager.active_scene.sound_manager, app.sound_manager)
        finally:
            app.shutdown()

    def test_step_once_event_dispatch_and_pending_transition(self) -> None:
        log: List[str] = []
        first = _SpyScene("first", log)
        second = _SpyScene("second", log)
        first.next_scene = second

        app = GameApp(initial_scene=first)
        try:
            pygame.event.clear()
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b))

            self.assertTrue(app.step_once())
            # Both events in the frame went only to 'first'; 'second' did not receive them
            self.assertIs(app.scene_manager.active_scene, second)
            self.assertEqual(
                log,
                [
                    f"first:event:{pygame.KEYDOWN}",
                    f"first:event:{pygame.KEYDOWN}",
                    "first:update",
                    "first:draw",
                ],
            )

            log.clear()
            self.assertTrue(app.step_once())
            self.assertEqual(log, ["second:update", "second:draw"])
        finally:
            app.shutdown()

    def test_pygame_quit_event_stops_app(self) -> None:
        app = GameApp()
        try:
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            self.assertFalse(app.step_once())
            self.assertFalse(app.running)
        finally:
            app.shutdown()

    def test_scene_manager_quit_request_stops_app(self) -> None:
        app = GameApp()
        try:
            app.scene_manager.request_quit()
            self.assertFalse(app.step_once())
            self.assertFalse(app.running)
        finally:
            app.shutdown()

    def test_run_and_clean_shutdown(self) -> None:
        app = GameApp()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        app.run()
        self.assertFalse(app.running)
        self.assertTrue(app._closed)
        # Idempotent second shutdown call does not raise
        app.shutdown()

    def test_init_failure_calls_pygame_quit(self) -> None:
        with patch("pygame.display.set_mode", side_effect=pygame.error("no display")), patch(
            "pygame.quit"
        ) as mock_quit:
            with self.assertRaises(pygame.error):
                GameApp()
            mock_quit.assert_called_once()

    def test_main_entry_point_runs_and_exits(self) -> None:
        with patch.object(GameApp, "run") as mock_run:
            app_entry.main()
            mock_run.assert_called_once()

    def test_videoresize_clamps_to_minimum_and_notifies_scene(self) -> None:
        resized: List[tuple[int, int]] = []

        class _ResizeSpyScene(_SpyScene):
            def on_resize(self, width: int, height: int) -> None:
                resized.append((width, height))

        scene = _ResizeSpyScene("resize_spy", [])
        app = GameApp(initial_scene=scene)
        try:
            pygame.event.clear()
            pygame.event.post(pygame.event.Event(pygame.VIDEORESIZE, w=400, h=300))
            self.assertTrue(app.step_once())
            self.assertEqual(
                app.screen.get_size(), (MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
            )
            self.assertEqual(resized, [(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)])
        finally:
            app.shutdown()


if __name__ == "__main__":
    unittest.main()
