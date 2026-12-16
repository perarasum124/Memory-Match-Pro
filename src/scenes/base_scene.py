"""Abstract base class for all application scenes."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Optional

import pygame

from src.audio.sound_manager import SoundManager
from src.core.resource_manager import ResourceManager

if TYPE_CHECKING:
    from src.core.scene_manager import SceneManager


class BaseScene(ABC):
    """Defines the lifecycle and per-frame interface for a game scene."""

    def __init__(
        self,
        scene_manager: Optional["SceneManager"] = None,
        resource_manager: Optional[ResourceManager] = None,
        sound_manager: Optional[SoundManager] = None,
    ) -> None:
        self.scene_manager = scene_manager
        self.resource_manager = resource_manager
        self.sound_manager = sound_manager

    def on_enter(self) -> None:
        """Called when this scene becomes the active scene."""

    def on_exit(self) -> None:
        """Called just before this scene is replaced by another scene."""

    def on_resize(self, width: int, height: int) -> None:
        """Called when the application window is resized."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Process a single Pygame event."""

    @abstractmethod
    def update(self, dt: float, current_time_ms: int) -> None:
        """Advance scene state by dt seconds."""

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Render the scene onto the provided Pygame surface."""
