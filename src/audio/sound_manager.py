"""Sound effect management with preloading, volume control, and muting."""

from pathlib import Path
from typing import Dict, Optional, Union

import pygame

from src.config import FLIP_SOUND_PATH
from src.core.resource_manager import ResourceManager


class SoundManager:
    """Manages preloaded sound effects, volume normalization, and mute state."""

    def __init__(
        self,
        resource_manager: Optional[ResourceManager] = None,
        volume: float = 0.8,
        muted: bool = False,
    ) -> None:
        self._resources = resource_manager or ResourceManager()
        self._sounds: Dict[str, pygame.mixer.Sound] = {}
        self._volume = self._clamp_volume(volume)
        self._muted = muted
        self._preload_defaults()

    @staticmethod
    def _clamp_volume(volume: float) -> float:
        return max(0.0, min(1.0, float(volume)))

    def _effective_volume(self) -> float:
        return 0.0 if self._muted else self._volume

    def _apply_volume_to_all(self) -> None:
        effective = self._effective_volume()
        for sound in self._sounds.values():
            sound.set_volume(effective)

    def _preload_defaults(self) -> None:
        if FLIP_SOUND_PATH.is_file():
            self.register_sound("flip", FLIP_SOUND_PATH)

    @property
    def volume(self) -> float:
        """Current unmuted volume in [0.0, 1.0]."""
        return self._volume

    def set_volume(self, volume: float) -> None:
        """Set master SFX volume, clamped to [0.0, 1.0]."""
        self._volume = self._clamp_volume(volume)
        self._apply_volume_to_all()

    @property
    def muted(self) -> bool:
        """Whether sound playback is currently muted."""
        return self._muted

    def set_muted(self, muted: bool) -> None:
        """Enable or disable mute state."""
        self._muted = bool(muted)
        self._apply_volume_to_all()

    def toggle_mute(self) -> bool:
        """Toggle mute state and return the new muted status."""
        self.set_muted(not self._muted)
        return self._muted

    def register_sound(self, name: str, path: Union[str, Path]) -> bool:
        """Preload a sound effect under a logical name. Returns True if loaded."""
        sound = self._resources.load_sound(path)
        if sound is None:
            return False
        sound.set_volume(self._effective_volume())
        self._sounds[name] = sound
        return True

    def has_sound(self, name: str) -> bool:
        """Return True if a sound effect is registered and ready."""
        return name in self._sounds

    def play(self, name: str) -> bool:
        """Play a registered sound effect if unmuted. Returns True if triggered."""
        if self._muted:
            return False
        sound = self._sounds.get(name)
        if sound is None:
            return False
        sound.set_volume(self._volume)
        sound.play()
        return True

    def play_flip(self) -> bool:
        """Convenience helper for playing the card flip sound effect."""
        return self.play("flip")
