"""Card entity with frame-rate-independent flip animation and rendering."""

from typing import Tuple

import pygame

from src.config import CARD_HEIGHT, CARD_WIDTH

# Baseline colors preserving original game appearance
COLOR_FRONT: Tuple[int, int, int] = (34, 139, 34)
COLOR_BACK: Tuple[int, int, int] = (30, 60, 90)
COLOR_BORDER: Tuple[int, int, int] = (0, 0, 0)
COLOR_TEXT_FRONT: Tuple[int, int, int] = (0, 0, 0)
COLOR_TEXT_BACK: Tuple[int, int, int] = (255, 255, 255)


class Card:
    """Represents a single memory card with flip state and animation."""

    def __init__(
        self,
        x: int,
        y: int,
        value: int,
        width: int = CARD_WIDTH,
        height: int = CARD_HEIGHT,
        flip_duration: float = 0.17,
    ) -> None:
        if flip_duration <= 0:
            raise ValueError("flip_duration must be positive.")

        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.value = value
        self.flip_duration = flip_duration

        self.flipped = False
        self.matched = False
        self.visible = True
        self.animating = False
        self.flip_progress = 0.0

    def can_flip(self) -> bool:
        """Return True if a user click is allowed to flip this card face-up."""
        return self.visible and not self.flipped and not self.matched and not self.animating

    def start_flip(self) -> bool:
        """Start a flip animation (face-down -> face-up or face-up -> face-down)."""
        if self.animating:
            return False
        self.animating = True
        self.flip_progress = 0.0
        return True

    def update(self, dt: float) -> None:
        """Advance flip animation using elapsed seconds dt."""
        if not self.animating or dt <= 0:
            return

        self.flip_progress += dt / self.flip_duration
        if self.flip_progress >= 1.0:
            self.flip_progress = 1.0
            self.animating = False
            self.flipped = not self.flipped

    def mark_matched(self) -> None:
        """Mark the card as matched and hide it from the board."""
        self.matched = True
        self.visible = False
        self.animating = False

    def contains_point(self, pos: Tuple[int, int]) -> bool:
        """Return True if screen coordinates pos fall inside this card."""
        return pygame.Rect(self.x, self.y, self.width, self.height).collidepoint(pos)

    def _is_showing_front(self) -> bool:
        if self.matched:
            return True
        if self.animating and self.flip_progress >= 0.5:
            return not self.flipped
        return self.flipped

    def draw(
        self,
        surface: pygame.Surface,
        front_font: pygame.font.Font,
        back_font: pygame.font.Font,
    ) -> None:
        """Render the card onto the given Pygame surface."""
        if not self.visible:
            return

        if self.animating:
            scale = 2.0 * abs(self.flip_progress - 0.5)
            draw_width = max(int(self.width * scale), 10)
        else:
            draw_width = self.width

        draw_x = self.x + (self.width - draw_width) // 2
        card_rect = pygame.Rect(draw_x, self.y, draw_width, self.height)

        showing_front = self._is_showing_front()
        fill_color = COLOR_FRONT if showing_front else COLOR_BACK
        pygame.draw.rect(surface, fill_color, card_rect)

        if draw_width > 20:
            if showing_front:
                text_surface = front_font.render(str(self.value), True, COLOR_TEXT_FRONT)
            else:
                text_surface = back_font.render("?", True, COLOR_TEXT_BACK)

            surface.blit(
                text_surface,
                (
                    card_rect.x + (draw_width - text_surface.get_width()) // 2,
                    card_rect.y + (self.height - text_surface.get_height()) // 2,
                ),
            )

        pygame.draw.rect(surface, COLOR_BORDER, card_rect, 2)
