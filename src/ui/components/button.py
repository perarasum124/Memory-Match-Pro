"""Lightweight reusable Pygame button component."""

from typing import Tuple

import pygame

Color = Tuple[int, int, int]


class Button:
    """Clickable rectangular UI button with hover state and centered label."""

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        bg_color: Color = (45, 90, 140),
        hover_color: Color = (70, 130, 180),
        text_color: Color = (255, 255, 255),
        border_color: Color = (20, 40, 70),
        border_radius: int = 10,
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_color = border_color
        self.border_radius = border_radius
        self.hovered: bool = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Process mouse motion/click events. Returns True if left-clicked."""
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True

        return False

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        """Render the button and centered text onto surface."""
        fill = self.hover_color if self.hovered else self.bg_color
        pygame.draw.rect(surface, fill, self.rect, border_radius=self.border_radius)
        pygame.draw.rect(
            surface, self.border_color, self.rect, width=2, border_radius=self.border_radius
        )

        label = font.render(self.text, True, self.text_color)
        label_pos = (
            self.rect.centerx - label.get_width() // 2,
            self.rect.centery - label.get_height() // 2,
        )
        surface.blit(label, label_pos)
