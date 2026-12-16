"""Main menu scene for Memory Match Pro."""

from typing import TYPE_CHECKING, Optional

import pygame

from src.audio.sound_manager import SoundManager
from src.config import APP_TITLE, WINDOW_HEIGHT, WINDOW_WIDTH
from src.core.resource_manager import ResourceManager
from src.scenes.base_scene import BaseScene
from src.ui.components.button import Button

if TYPE_CHECKING:
    from src.core.scene_manager import SceneManager

BG_COLOR = (24, 34, 52)
TITLE_COLOR = (255, 255, 255)
SUBTITLE_COLOR = (180, 198, 224)


class MainMenuScene(BaseScene):
    """Displays the game title and Start/Quit navigation."""

    def __init__(
        self,
        scene_manager: Optional["SceneManager"] = None,
        resource_manager: Optional[ResourceManager] = None,
        sound_manager: Optional[SoundManager] = None,
    ) -> None:
        super().__init__(
            scene_manager=scene_manager,
            resource_manager=resource_manager or ResourceManager(),
            sound_manager=sound_manager,
        )

        button_width = 260
        button_height = 64
        center_x = (WINDOW_WIDTH - button_width) // 2

        self.start_button = Button(
            rect=pygame.Rect(center_x, 360, button_width, button_height),
            text="Start Game",
            bg_color=(34, 139, 84),
            hover_color=(46, 175, 108),
            border_color=(20, 90, 54),
        )
        self.quit_button = Button(
            rect=pygame.Rect(center_x, 450, button_width, button_height),
            text="Quit",
            bg_color=(165, 45, 55),
            hover_color=(205, 60, 72),
            border_color=(105, 25, 32),
        )
        self.on_resize(WINDOW_WIDTH, WINDOW_HEIGHT)

    def on_enter(self) -> None:
        """Align menu layout to current display dimensions if available."""
        surface = pygame.display.get_surface()
        if surface is not None:
            self.on_resize(*surface.get_size())

    def on_resize(self, width: int, height: int) -> None:
        """Recenter menu buttons when the window is resized."""
        button_width = self.start_button.rect.width
        button_height = self.start_button.rect.height
        center_x = (width - button_width) // 2
        start_y = max(280, height // 2 - 40)
        self.start_button.rect.topleft = (center_x, start_y)
        self.quit_button.rect.topleft = (center_x, start_y + button_height + 26)

    def _start_game(self) -> None:
        if self.scene_manager is None:
            return
        from src.scenes.gameplay_scene import GameplayScene

        next_scene = GameplayScene(
            scene_manager=self.scene_manager,
            resource_manager=self.resource_manager,
            sound_manager=self.sound_manager,
        )
        self.scene_manager.change_scene(next_scene)

    def _quit_game(self) -> None:
        if self.scene_manager is not None:
            self.scene_manager.request_quit()

    def handle_event(self, event: pygame.event.Event) -> None:
        """Handle button clicks and Enter/Space/Escape shortcuts."""
        if self.start_button.handle_event(event):
            self._start_game()
            return

        if self.quit_button.handle_event(event):
            self._quit_game()
            return

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._start_game()
            elif event.key == pygame.K_ESCAPE:
                self._quit_game()

    def update(self, dt: float, current_time_ms: int) -> None:
        """Menu scene has no per-frame simulation updates."""

    def draw(self, surface: pygame.Surface) -> None:
        """Render title, subtitle, and menu buttons onto surface."""
        surface.fill(BG_COLOR)
        assert self.resource_manager is not None
        width, height = surface.get_size()

        title_font = self.resource_manager.get_font(72, bold=True)
        subtitle_font = self.resource_manager.get_font(32)
        button_font = self.resource_manager.get_font(36, bold=True)
        hint_font = self.resource_manager.get_font(24)

        title_surf = title_font.render(APP_TITLE, True, TITLE_COLOR)
        subtitle_surf = subtitle_font.render(
            "Match all pairs before time runs out!", True, SUBTITLE_COLOR
        )
        hint_surf = hint_font.render(
            "Press ENTER or SPACE to Start  |  ESC to Quit", True, SUBTITLE_COLOR
        )

        title_y = max(80, self.start_button.rect.y - 180)
        surface.blit(title_surf, ((width - title_surf.get_width()) // 2, title_y))
        surface.blit(
            subtitle_surf, ((width - subtitle_surf.get_width()) // 2, title_y + 85)
        )

        self.start_button.draw(surface, button_font)
        self.quit_button.draw(surface, button_font)

        hint_y = min(height - 50, self.quit_button.rect.bottom + 44)
        surface.blit(hint_surf, ((width - hint_surf.get_width()) // 2, hint_y))
