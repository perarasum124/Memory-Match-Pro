"""Unit tests for BaseScene and SceneManager."""

import os
import unittest
from typing import List, Tuple

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.core.scene_manager import SceneManager
from src.scenes.base_scene import BaseScene


class _RecordingScene(BaseScene):
    """Concrete test scene that records lifecycle and loop calls."""

    def __init__(self, name: str, log: List[str], **kwargs) -> None:
        super().__init__(**kwargs)
        self.name = name
        self.log = log
        self.events: List[pygame.event.Event] = []
        self.updates: List[Tuple[float, int]] = []
        self.drawn_surfaces: List[pygame.Surface] = []

    def on_enter(self) -> None:
        self.log.append(f"{self.name}:enter")

    def on_exit(self) -> None:
        self.log.append(f"{self.name}:exit")

    def handle_event(self, event: pygame.event.Event) -> None:
        self.events.append(event)
        self.log.append(f"{self.name}:event")

    def update(self, dt: float, current_time_ms: int) -> None:
        self.updates.append((dt, current_time_ms))
        self.log.append(f"{self.name}:update")

    def draw(self, surface: pygame.Surface) -> None:
        self.drawn_surfaces.append(surface)
        self.log.append(f"{self.name}:draw")


class TestSceneManager(unittest.TestCase):
    """Verify BaseScene contract and SceneManager deferred transitions."""

    def test_base_scene_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            BaseScene()  # type: ignore[abstract]

    def test_initial_scene_activation_and_manager_injection(self) -> None:
        log: List[str] = []
        scene = _RecordingScene("menu", log)
        manager = SceneManager(scene)

        self.assertIs(manager.active_scene, scene)
        self.assertIs(scene.scene_manager, manager)
        self.assertFalse(manager.should_quit)
        self.assertFalse(manager.has_pending_transition)
        self.assertEqual(log, ["menu:enter"])

    def test_invalid_none_scene_raises(self) -> None:
        with self.assertRaises(ValueError):
            SceneManager(None)  # type: ignore[arg-type]

        manager = SceneManager(_RecordingScene("menu", []))
        with self.assertRaises(ValueError):
            manager.change_scene(None)  # type: ignore[arg-type]

    def test_deferred_transition_and_lifecycle_order(self) -> None:
        log: List[str] = []
        first = _RecordingScene("first", log)
        second = _RecordingScene("second", log)
        manager = SceneManager(first)

        # No-op when nothing is pending
        self.assertFalse(manager.apply_pending_transition())

        manager.change_scene(second)
        self.assertTrue(manager.has_pending_transition)
        # Active scene must NOT swap until apply_pending_transition()
        self.assertIs(manager.active_scene, first)
        self.assertEqual(log, ["first:enter"])

        # Apply transition
        self.assertTrue(manager.apply_pending_transition())
        self.assertFalse(manager.has_pending_transition)
        self.assertIs(manager.active_scene, second)
        self.assertIs(second.scene_manager, manager)
        self.assertEqual(log, ["first:enter", "first:exit", "second:enter"])

    def test_multiple_change_scene_requests_last_wins(self) -> None:
        log: List[str] = []
        first = _RecordingScene("first", log)
        skipped = _RecordingScene("skipped", log)
        final = _RecordingScene("final", log)
        manager = SceneManager(first)

        manager.change_scene(skipped)
        manager.change_scene(final)
        self.assertTrue(manager.apply_pending_transition())

        self.assertIs(manager.active_scene, final)
        self.assertEqual(log, ["first:enter", "first:exit", "final:enter"])

    def test_on_enter_queuing_transition_is_preserved(self) -> None:
        log: List[str] = []
        first = _RecordingScene("first", log)
        third = _RecordingScene("third", log)

        class _RedirectScene(_RecordingScene):
            def on_enter(self) -> None:
                super().on_enter()
                self.scene_manager.change_scene(third)

        second = _RedirectScene("second", log)
        manager = SceneManager(first)
        manager.change_scene(second)

        self.assertTrue(manager.apply_pending_transition())
        self.assertIs(manager.active_scene, second)
        self.assertTrue(manager.has_pending_transition)

        self.assertTrue(manager.apply_pending_transition())
        self.assertIs(manager.active_scene, third)
        self.assertEqual(
            log,
            ["first:enter", "first:exit", "second:enter", "second:exit", "third:enter"],
        )

    def test_event_update_and_draw_delegation(self) -> None:
        log: List[str] = []
        scene = _RecordingScene("game", log)
        manager = SceneManager(scene)

        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
        surface = pygame.Surface((100, 100))

        manager.handle_event(event)
        manager.update(0.016, 1200)
        manager.draw(surface)

        self.assertEqual(scene.events, [event])
        self.assertEqual(scene.updates, [(0.016, 1200)])
        self.assertEqual(scene.drawn_surfaces, [surface])
        self.assertEqual(log, ["game:enter", "game:event", "game:update", "game:draw"])

    def test_request_quit(self) -> None:
        manager = SceneManager(_RecordingScene("menu", []))
        self.assertFalse(manager.should_quit)
        manager.request_quit()
        self.assertTrue(manager.should_quit)


if __name__ == "__main__":
    unittest.main()
