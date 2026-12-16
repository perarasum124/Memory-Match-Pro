"""Desktop application runner and main Pygame loop for Memory Match Pro."""

from typing import Optional

import pygame

from src.audio.sound_manager import SoundManager
from src.config import (
    APP_TITLE,
    FPS,
    MIN_WINDOW_HEIGHT,
    MIN_WINDOW_WIDTH,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from src.core.resource_manager import ResourceManager
from src.core.scene_manager import SceneManager
from src.scenes.base_scene import BaseScene
from src.scenes.main_menu_scene import MainMenuScene


class GameApp:
    """Owns Pygame initialization, the main loop, and clean shutdown."""

    def __init__(
        self,
        resource_manager: Optional[ResourceManager] = None,
        sound_manager: Optional[SoundManager] = None,
        initial_scene: Optional[BaseScene] = None,
        max_dt: float = 0.1,
    ) -> None:
        self.max_dt = max_dt
        self.running = False
        self._closed = False

        pygame.init()
        try:
            self.screen = pygame.display.set_mode(
                (WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE
            )
            pygame.display.set_caption(APP_TITLE)
            self.clock = pygame.time.Clock()

            self.resource_manager = resource_manager or ResourceManager()
            self.sound_manager = sound_manager or SoundManager(
                resource_manager=self.resource_manager
            )

            start_scene = initial_scene or MainMenuScene(
                resource_manager=self.resource_manager,
                sound_manager=self.sound_manager,
            )
            self.scene_manager = SceneManager(start_scene)
            self.running = True
        except Exception:
            pygame.quit()
            raise

    def step_once(self) -> bool:
        """Execute a single frame of input, update, render, and safe transition.

        Returns:
            True if the application should continue running, False to exit.
        """
        if not self.running or self.scene_manager.should_quit:
            self.running = False
            return False

        dt = min(self.clock.tick(FPS) / 1000.0, self.max_dt)
        current_time_ms = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return False
            if event.type == pygame.VIDEORESIZE:
                clamped_w = max(MIN_WINDOW_WIDTH, event.w)
                clamped_h = max(MIN_WINDOW_HEIGHT, event.h)
                self.screen = pygame.display.set_mode(
                    (clamped_w, clamped_h), pygame.RESIZABLE
                )
                self.scene_manager.handle_resize(clamped_w, clamped_h)
                continue
            self.scene_manager.handle_event(event)
            if self.scene_manager.should_quit:
                self.running = False
                return False

        self.scene_manager.update(dt, current_time_ms)
        if self.scene_manager.should_quit:
            self.running = False
            return False

        self.scene_manager.draw(self.screen)
        pygame.display.flip()

        # Apply transitions only after the frame finishes so events never bleed
        self.scene_manager.apply_pending_transition()
        return True

    def run(self) -> None:
        """Run the main application loop until quit, then shut down cleanly."""
        try:
            while self.step_once():
                pass
        finally:
            self.shutdown()

    def shutdown(self) -> None:
        """Shut down Pygame safely (idempotent)."""
        if not self._closed:
            self._closed = True
            self.running = False
            pygame.quit()
