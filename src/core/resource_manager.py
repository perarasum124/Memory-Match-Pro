"""Centralized resource loading and caching for fonts, images, and sounds."""

from pathlib import Path
from typing import Dict, Optional, Tuple, Union

import pygame

FontKey = Tuple[Optional[str], int, bool, bool]
ImageKey = Tuple[str, bool]


class ResourceManager:
    """Loads and caches Pygame fonts, images, and sound effects."""

    def __init__(self) -> None:
        self._fonts: Dict[FontKey, pygame.font.Font] = {}
        self._images: Dict[ImageKey, pygame.Surface] = {}
        self._sounds: Dict[str, pygame.mixer.Sound] = {}

    def get_font(
        self,
        size: int,
        font_name: Optional[Union[str, Path]] = None,
        bold: bool = False,
        italic: bool = False,
    ) -> pygame.font.Font:
        """Return a cached Pygame font, loading from file or system font."""
        if size <= 0:
            raise ValueError("Font size must be a positive integer.")

        if not pygame.font.get_init():
            pygame.font.init()

        normalized_name = str(font_name) if font_name is not None else None
        key: FontKey = (normalized_name, size, bold, italic)
        if key in self._fonts:
            return self._fonts[key]

        if normalized_name is not None and Path(normalized_name).is_file():
            font = pygame.font.Font(normalized_name, size)
            if bold:
                font.set_bold(True)
            if italic:
                font.set_italic(True)
        else:
            font = pygame.font.SysFont(normalized_name, size, bold=bold, italic=italic)

        self._fonts[key] = font
        return font

    def load_image(
        self, path: Union[str, Path], convert_alpha: bool = True
    ) -> pygame.Surface:
        """Return a cached Surface loaded from disk."""
        resolved = Path(path).resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Image file not found: {resolved}")

        key: ImageKey = (str(resolved), convert_alpha)
        if key in self._images:
            return self._images[key]

        surface = pygame.image.load(str(resolved))
        if pygame.display.get_surface() is not None:
            surface = surface.convert_alpha() if convert_alpha else surface.convert()

        self._images[key] = surface
        return surface

    def load_sound(self, path: Union[str, Path]) -> Optional[pygame.mixer.Sound]:
        """Return a cached Sound loaded from disk, or None if mixer is unavailable."""
        resolved = Path(path).resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Sound file not found: {resolved}")

        key = str(resolved)
        if key in self._sounds:
            return self._sounds[key]

        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init()
            except pygame.error:
                return None

        try:
            sound = pygame.mixer.Sound(key)
        except pygame.error:
            return None

        self._sounds[key] = sound
        return sound

    def clear_cache(self) -> None:
        """Clear all cached fonts, images, and sounds."""
        self._fonts.clear()
        self._images.clear()
        self._sounds.clear()
