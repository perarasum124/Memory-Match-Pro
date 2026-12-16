"""Gameplay scene connecting GameSession and Board to Pygame."""

from typing import TYPE_CHECKING, Optional

import pygame

from src.audio.sound_manager import SoundManager
from src.config import HUD_HEIGHT, WINDOW_HEIGHT, WINDOW_WIDTH
from src.core.resource_manager import ResourceManager
from src.gameplay.modes import CLASSIC_MODE
from src.gameplay.session import GameSession, GameState
from src.scenes.base_scene import BaseScene
from src.ui.components.pause_overlay import PauseOverlay

if TYPE_CHECKING:
    from src.core.scene_manager import SceneManager

BG_COLOR = (242, 245, 249)
HUD_BG_COLOR = (228, 234, 243)
HUD_BORDER_COLOR = (195, 206, 222)
TEXT_COLOR = (20, 28, 40)
WIN_COLOR = (34, 139, 34)
LOSS_COLOR = (200, 30, 30)
BOARD_TOP_PADDING = 16
BOARD_BOTTOM_PADDING = 28
BOARD_SIDE_PADDING = 36


class GameplayScene(BaseScene):
    """Handles gameplay input, HUD rendering, and GameSession state overlays."""

    def __init__(
        self,
        scene_manager: Optional["SceneManager"] = None,
        resource_manager: Optional[ResourceManager] = None,
        sound_manager: Optional[SoundManager] = None,
        session: Optional[GameSession] = None,
    ) -> None:
        super().__init__(
            scene_manager=scene_manager,
            resource_manager=resource_manager or ResourceManager(),
            sound_manager=sound_manager,
        )
        self.session: GameSession = session or GameSession(
            mode=CLASSIC_MODE,
            sound_manager=self.sound_manager,
        )
        self._viewport_width = WINDOW_WIDTH
        self._viewport_height = WINDOW_HEIGHT
        self.pause_overlay = PauseOverlay(self._viewport_width, self._viewport_height)
        self._sync_board_layout()

    def _sync_board_layout(self) -> None:
        self.session.board.update_layout(
            board_width=self._viewport_width,
            board_height=self._viewport_height,
            top_margin=HUD_HEIGHT + BOARD_TOP_PADDING,
            bottom_margin=BOARD_BOTTOM_PADDING,
            side_margin=BOARD_SIDE_PADDING,
        )

    def on_enter(self) -> None:
        """Sync board layout with the active display surface on scene entry."""
        surface = pygame.display.get_surface()
        if surface is not None:
            self.on_resize(*surface.get_size())

    def on_resize(self, width: int, height: int) -> None:
        """Reflow the board and pause overlay cleanly when the window is resized."""
        self._viewport_width = width
        self._viewport_height = height
        self.pause_overlay.on_resize(width, height)
        self._sync_board_layout()

    def _return_to_menu(self) -> None:
        if self.scene_manager is None:
            return
        from src.scenes.main_menu_scene import MainMenuScene

        menu_scene = MainMenuScene(
            scene_manager=self.scene_manager,
            resource_manager=self.resource_manager,
            sound_manager=self.sound_manager,
        )
        self.scene_manager.change_scene(menu_scene)

    def handle_event(self, event: pygame.event.Event) -> None:
        """Forward clicks to GameSession and handle pause, level, and menu actions."""
        if self.session.state == GameState.PAUSED:
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE,
                pygame.K_p,
            ):
                self.session.resume(pygame.time.get_ticks())
                return

            action = self.pause_overlay.handle_event(event)
            if action == "resume":
                self.session.resume(pygame.time.get_ticks())
            elif action == "restart":
                self.session.restart_game()
                self._sync_board_layout()
            elif action == "menu":
                self._return_to_menu()
            return

        if event.type == pygame.KEYDOWN:
            if self.session.state == GameState.PLAYING:
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    self.session.pause(pygame.time.get_ticks())
                return

            if event.key == pygame.K_ESCAPE:
                self._return_to_menu()
                return

            if self.session.state == GameState.LEVEL_WON:
                if self.session.next_level():
                    self._sync_board_layout()
            elif self.session.state in (GameState.GAME_OVER, GameState.GAME_COMPLETED):
                self.session.restart_game()
                self._sync_board_layout()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.session.handle_click(event.pos, pygame.time.get_ticks())

    def update(self, dt: float, current_time_ms: int) -> None:
        """Advance the active GameSession."""
        self.session.update(dt, current_time_ms)

    def _draw_hud(self, surface: pygame.Surface) -> None:
        assert self.resource_manager is not None
        width, _ = surface.get_size()
        hud_font = self.resource_manager.get_font(max(24, min(36, width // 36)))

        pygame.draw.rect(surface, HUD_BG_COLOR, pygame.Rect(0, 0, width, HUD_HEIGHT))
        pygame.draw.line(
            surface, HUD_BORDER_COLOR, (0, HUD_HEIGHT - 1), (width, HUD_HEIGHT - 1), 2
        )

        timer_text = hud_font.render(
            f"Time Left: {int(self.session.time_remaining)}s", True, TEXT_COLOR
        )
        stats_text = hud_font.render(
            f"Pairs: {self.session.matched_pairs}/{self.session.total_pairs}"
            f"  |  Attempts: {self.session.attempts}",
            True,
            TEXT_COLOR,
        )
        level_text = hud_font.render(
            f"Level {self.session.level_index + 1}/{self.session.total_levels}",
            True,
            TEXT_COLOR,
        )

        text_y = (HUD_HEIGHT - timer_text.get_height()) // 2
        surface.blit(timer_text, (28, text_y))
        surface.blit(stats_text, ((width - stats_text.get_width()) // 2, text_y))
        surface.blit(level_text, (width - level_text.get_width() - 28, text_y))

    def _draw_overlay(self, surface: pygame.Surface) -> None:
        assert self.resource_manager is not None
        width, height = surface.get_size()
        big_font = self.resource_manager.get_font(max(36, min(60, width // 22)), bold=True)
        sub_font = self.resource_manager.get_font(max(22, min(32, width // 40)))

        if self.session.state == GameState.LEVEL_WON:
            heading = big_font.render(
                f"Level {self.session.level_index + 1} Complete!", True, WIN_COLOR
            )
            prompt = sub_font.render(
                "Press any key for next level (ESC for Menu)", True, TEXT_COLOR
            )
        elif self.session.state == GameState.GAME_OVER:
            heading = big_font.render("GAME OVER!", True, LOSS_COLOR)
            prompt = sub_font.render(
                "Press any key to restart (ESC for Menu)", True, TEXT_COLOR
            )
        else:
            heading = big_font.render("You Finished The Game!", True, WIN_COLOR)
            prompt = sub_font.render(
                f"Total Attempts: {self.session.total_attempts}  |  "
                "Press any key to play again (ESC for Menu)",
                True,
                TEXT_COLOR,
            )

        banner_w = min(width - 80, max(heading.get_width(), prompt.get_width()) + 80)
        banner_h = 150
        banner_x = (width - banner_w) // 2
        banner_y = HUD_HEIGHT + ((height - HUD_HEIGHT) - banner_h) // 2

        banner = pygame.Surface((banner_w, banner_h), pygame.SRCALPHA)
        banner.fill((255, 255, 255, 235))
        surface.blit(banner, (banner_x, banner_y))
        pygame.draw.rect(
            surface,
            HUD_BORDER_COLOR,
            pygame.Rect(banner_x, banner_y, banner_w, banner_h),
            width=2,
            border_radius=12,
        )

        surface.blit(heading, ((width - heading.get_width()) // 2, banner_y + 24))
        surface.blit(prompt, ((width - prompt.get_width()) // 2, banner_y + 94))

    def draw(self, surface: pygame.Surface) -> None:
        """Render board, HUD, and active state overlay onto surface."""
        surface.fill(BG_COLOR)
        assert self.resource_manager is not None

        if self.session.state != GameState.GAME_COMPLETED:
            self.session.board.draw(surface, self.resource_manager)
            self._draw_hud(surface)

        if self.session.state == GameState.PAUSED:
            self.pause_overlay.draw(surface, self.resource_manager)
        elif self.session.state != GameState.PLAYING:
            self._draw_overlay(surface)
