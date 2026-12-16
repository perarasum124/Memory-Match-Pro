"""Board entity managing card grid layout, matching, and reset."""

import random
from typing import List, Optional, Tuple

import pygame

from src.config import (
    CARD_GAP,
    CARD_HEIGHT,
    CARD_WIDTH,
    MISMATCH_DELAY_MS,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
)
from src.core.resource_manager import ResourceManager
from src.entities.card import Card


class Board:
    """Manages a grid of memory cards, selection state, and match resolution."""

    def __init__(
        self,
        num_pairs: int,
        board_width: int = WINDOW_WIDTH,
        board_height: int = WINDOW_HEIGHT,
        card_width: int = CARD_WIDTH,
        card_height: int = CARD_HEIGHT,
        gap: int = CARD_GAP,
        mismatch_delay_ms: int = MISMATCH_DELAY_MS,
        rng: Optional[random.Random] = None,
        top_margin: int = 0,
        bottom_margin: int = 0,
        side_margin: int = 0,
    ) -> None:
        if num_pairs < 1:
            raise ValueError("num_pairs must be at least 1.")

        self.num_pairs = num_pairs
        self.board_width = board_width
        self.board_height = board_height
        self.base_card_width = card_width
        self.base_card_height = card_height
        self.base_gap = gap
        self.card_width = card_width
        self.card_height = card_height
        self.gap = gap
        self.top_margin = top_margin
        self.bottom_margin = bottom_margin
        self.side_margin = side_margin
        self.mismatch_delay_ms = mismatch_delay_ms
        self._rng = rng or random.Random()

        self.cards: List[Card] = []
        self.first_card: Optional[Card] = None
        self.second_card: Optional[Card] = None
        self._delay_until_ms: Optional[int] = None

        self.reset(num_pairs)

    @property
    def is_locked(self) -> bool:
        """Return True while two selected cards are awaiting resolution."""
        return self._delay_until_ms is not None

    @property
    def is_cleared(self) -> bool:
        """Return True when all cards on the board have been matched and hidden."""
        return bool(self.cards) and all(not card.visible for card in self.cards)

    def shift_delay(self, delta_ms: int) -> None:
        """Shift any pending pair-resolution deadline forward by delta_ms."""
        if self._delay_until_ms is not None and delta_ms > 0:
            self._delay_until_ms += delta_ms

    def reset(self, num_pairs: Optional[int] = None) -> None:
        """Reset board state and generate a fresh shuffled grid of cards."""
        if num_pairs is not None:
            if num_pairs < 1:
                raise ValueError("num_pairs must be at least 1.")
            self.num_pairs = num_pairs

        self.first_card = None
        self.second_card = None
        self._delay_until_ms = None
        self.cards = self._generate_cards(self.num_pairs)

    def _compute_grid_geometry(
        self, num_pairs: int
    ) -> Tuple[int, int, int, int, int, int, int]:
        total_cards = num_pairs * 2
        cols = int(total_cards ** 0.5)
        rows = (total_cards + cols - 1) // cols

        avail_w = max(120, self.board_width - 2 * self.side_margin)
        avail_h = max(120, self.board_height - self.top_margin - self.bottom_margin)

        base_w = self.base_card_width
        base_h = self.base_card_height
        base_g = self.base_gap

        needed_w = cols * base_w + (cols - 1) * base_g
        needed_h = rows * base_h + (rows - 1) * base_g
        scale = min(1.0, avail_w / needed_w, avail_h / needed_h)

        card_w = max(28, int(base_w * scale))
        card_h = max(39, int(base_h * scale))
        gap = max(6, int(base_g * scale))

        grid_width = cols * card_w + (cols - 1) * gap
        grid_height = rows * card_h + (rows - 1) * gap
        offset_x = self.side_margin + (avail_w - grid_width) // 2
        offset_y = self.top_margin + (avail_h - grid_height) // 2
        return cols, rows, card_w, card_h, gap, offset_x, offset_y

    def update_layout(
        self,
        board_width: int,
        board_height: int,
        top_margin: Optional[int] = None,
        bottom_margin: Optional[int] = None,
        side_margin: Optional[int] = None,
    ) -> None:
        """Recalculate card sizes and positions for updated window dimensions."""
        self.board_width = board_width
        self.board_height = board_height
        if top_margin is not None:
            self.top_margin = top_margin
        if bottom_margin is not None:
            self.bottom_margin = bottom_margin
        if side_margin is not None:
            self.side_margin = side_margin

        cols, rows, card_w, card_h, gap, offset_x, offset_y = self._compute_grid_geometry(
            self.num_pairs
        )
        self.card_width = card_w
        self.card_height = card_h
        self.gap = gap

        for idx, card in enumerate(self.cards):
            row = idx // cols
            col = idx % cols
            if row < rows:
                card.x = offset_x + col * (card_w + gap)
                card.y = offset_y + row * (card_h + gap)
                card.width = card_w
                card.height = card_h

    def _generate_cards(self, num_pairs: int) -> List[Card]:
        card_values = list(range(1, num_pairs + 1)) * 2
        self._rng.shuffle(card_values)

        cols, rows, card_w, card_h, gap, offset_x, offset_y = self._compute_grid_geometry(
            num_pairs
        )
        self.card_width = card_w
        self.card_height = card_h
        self.gap = gap

        cards: List[Card] = []
        for row in range(rows):
            for col in range(cols):
                if not card_values:
                    break
                x = offset_x + col * (card_w + gap)
                y = offset_y + row * (card_h + gap)
                value = card_values.pop()
                cards.append(
                    Card(
                        x=x,
                        y=y,
                        value=value,
                        width=card_w,
                        height=card_h,
                    )
                )
        return cards

    def handle_click(self, pos: Tuple[int, int], current_time_ms: int) -> bool:
        """Process a mouse click at pos. Returns True if a card started flipping."""
        if self.is_locked:
            return False

        for card in self.cards:
            if card.can_flip() and card.contains_point(pos):
                card.start_flip()
                if self.first_card is None:
                    self.first_card = card
                elif self.second_card is None:
                    self.second_card = card
                    self._delay_until_ms = current_time_ms + self.mismatch_delay_ms
                return True

        return False

    def update(self, dt: float, current_time_ms: int) -> Optional[bool]:
        """Resolve pending pairs if delay elapsed and update card animations.

        Returns:
            True if a pending pair matched, False if mismatched, None otherwise.
        """
        resolution: Optional[bool] = None

        if self._delay_until_ms is not None and current_time_ms >= self._delay_until_ms:
            if self.first_card is not None and self.second_card is not None:
                if self.first_card.value == self.second_card.value:
                    self.first_card.mark_matched()
                    self.second_card.mark_matched()
                    resolution = True
                else:
                    self.first_card.start_flip()
                    self.second_card.start_flip()
                    resolution = False

            self.first_card = None
            self.second_card = None
            self._delay_until_ms = None

        for card in self.cards:
            card.update(dt)

        return resolution

    def draw(self, surface: pygame.Surface, resource_manager: ResourceManager) -> None:
        """Draw all visible cards onto surface using cached fonts."""
        front_font = resource_manager.get_font(max(20, int(self.card_height * 0.32)))
        back_font = resource_manager.get_font(max(24, int(self.card_height * 0.42)))
        for card in self.cards:
            card.draw(surface, front_font, back_font)
