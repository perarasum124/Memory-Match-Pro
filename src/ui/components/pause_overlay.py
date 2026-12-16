"""Reusable pause menu overlay using Button components."""

from typing import Optional

import pygame

from src.config import WINDOW_HEIGHT, WINDOW_WIDTH
from src.core.resource_manager import ResourceManager
from src.ui.components.button import Button

BACKDROP_COLOR = (15, 22, 36, 175)
PANEL_COLOR = (30, 42, 64)
PANEL_BORDER_COLOR = (90, 120, 165)
TITLE_COLOR = (255, 255, 255)


class PauseOverlay:
    """Centered modal pause overlay with Resume, Restart, and Main Menu buttons."""

    def __init__(
        self,
        viewport_width: int = WINDOW_WIDTH,
        viewport_height: int = WINDOW_HEIGHT,
    ) -> None:
        self.panel_width = 360
        self.panel_height = 340
        self.panel_rect = pygame.Rect(0, 0, self.panel_width, self.panel_height)

        btn_w, btn_h = 240, 52
        self.resume_button = Button(
            rect=pygame.Rect(0, 0, btn_w, btn_h),
            text="Resume",
            bg_color=(34, 139, 84),
            hover_color=(46, 175, 108),
            border_color=(20, 90, 54),
        )
        self.restart_button = Button(
            rect=pygame.Rect(0, 0, btn_w, btn_h),
            text="Restart",
            bg_color=(45, 90, 140),
            hover_color=(70, 130, 180),
            border_color=(20, 40, 70),
        )
        self.menu_button = Button(
            rect=pygame.Rect(0, 0, btn_w, btn_h),
            text="Main Menu",
            bg_color=(165, 45, 55),
            hover_color=(205, 60, 72),
            border_color=(105, 25, 32),
        )
        self.on_resize(viewport_width, viewport_height)

    def on_resize(self, width: int, height: int) -> None:
        """Recenter the pause panel and buttons for the given viewport size."""
        self.panel_rect.center = (width // 2, height // 2)
        btn_x = self.panel_rect.centerx - self.resume_button.rect.width // 2
        first_y = self.panel_rect.top + 100
        spacing = 68

        self.resume_button.rect.topleft = (btn_x, first_y)
        self.restart_button.rect.topleft = (btn_x, first_y + spacing)
        self.menu_button.rect.topleft = (btn_x, first_y + spacing * 2)

    def handle_event(self, event: pygame.event.Event) -> Optional[str]:
        """Process mouse events for the pause buttons.

        Returns:
            "resume", "restart", "menu", or None.
        """
        if self.resume_button.handle_event(event):
            return "resume"
        if self.restart_button.handle_event(event):
            return "restart"
        if self.menu_button.handle_event(event):
            return "menu"
        return None

    def draw(
        self, surface: pygame.Surface, resource_manager: ResourceManager
    ) -> None:
        """Render the semi-transparent backdrop, pause panel, and buttons."""
        width, height = surface.get_size()
        backdrop = pygame.Surface((width, height), pygame.SRCALPHA)
        backdrop.fill(BACKDROP_COLOR)
        surface.blit(backdrop, (0, 0))

        pygame.draw.rect(surface, PANEL_COLOR, self.panel_rect, border_radius=14)
        pygame.draw.rect(
            surface,
            PANEL_BORDER_COLOR,
            self.panel_rect,
            width=2,
            border_radius=14,
        )

        title_font = resource_manager.get_font(48, bold=True)
        button_font = resource_manager.get_font(30, bold=True)

        title_surf = title_font.render("PAUSED", True, TITLE_COLOR)
        title_x = self.panel_rect.centerx - title_surf.get_width() // 2
        title_y = self.panel_rect.top + 28
        surface.blit(title_surf, (title_x, title_y))

        self.resume_button.draw(surface, button_font)
        self.restart_button.draw(surface, button_font)
        self.menu_button.draw(surface, button_font)
