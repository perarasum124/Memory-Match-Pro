"""Scene lifecycle manager with safe deferred transitions."""

from typing import Optional

import pygame

from src.scenes.base_scene import BaseScene


class SceneManager:
    """Manages the active scene, deferred transitions, and quit requests."""

    def __init__(self, initial_scene: BaseScene) -> None:
        if initial_scene is None:
            raise ValueError("initial_scene cannot be None.")

        self.active_scene: BaseScene = initial_scene
        if self.active_scene.scene_manager is None:
            self.active_scene.scene_manager = self
        self._pending_scene: Optional[BaseScene] = None
        self.should_quit: bool = False
        self.active_scene.on_enter()

    @property
    def has_pending_transition(self) -> bool:
        """Return True if a scene transition is queued."""
        return self._pending_scene is not None

    def change_scene(self, next_scene: BaseScene) -> None:
        """Queue a scene transition to be applied at a safe point in the loop."""
        if next_scene is None:
            raise ValueError("next_scene cannot be None.")
        self._pending_scene = next_scene

    def apply_pending_transition(self) -> bool:
        """Apply a queued transition if present. Returns True if a swap occurred."""
        if self._pending_scene is None:
            return False

        next_scene = self._pending_scene
        self._pending_scene = None

        self.active_scene.on_exit()
        self.active_scene = next_scene
        if self.active_scene.scene_manager is None:
            self.active_scene.scene_manager = self
        self.active_scene.on_enter()
        return True

    def handle_event(self, event: pygame.event.Event) -> None:
        """Forward an event to the active scene."""
        self.active_scene.handle_event(event)

    def update(self, dt: float, current_time_ms: int) -> None:
        """Update the active scene."""
        self.active_scene.update(dt, current_time_ms)

    def draw(self, surface: pygame.Surface) -> None:
        """Render the active scene onto surface."""
        self.active_scene.draw(surface)

    def handle_resize(self, width: int, height: int) -> None:
        """Notify the active scene that the window was resized."""
        self.active_scene.on_resize(width, height)

    def request_quit(self) -> None:
        """Signal the application loop to shut down cleanly."""
        self.should_quit = True
