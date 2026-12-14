import pygame
import random
import time

pygame.init()

# Constants
WIDTH, HEIGHT = 1400, 800
CARD_WIDTH, CARD_HEIGHT = 100, 140
GAP = 20
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLUE = (70, 130, 180)
DARK_BLUE = (30, 60, 90)
BLACK = (0, 0, 0)
GREEN = (34, 139, 34)
RED = (200, 30, 30)

# Screen setup
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Card Match Game")
clock = pygame.time.Clock()

# Fonts
font = pygame.font.SysFont(None, 44)
big_font = pygame.font.SysFont(None, 64)
back_font = pygame.font.SysFont(None, 60)


# Levels
levels = [
    {"pairs": 3, "time": 15},
    {"pairs": 6, "time": 35},
    {"pairs": 8, "time": 60},
    {"pairs": 10, "time": 120},
]

# Card class
class Card:
    def __init__(self, x, y, value):
        self.base_x = x
        self.base_y = y
        self.value = value
        self.flipped = False
        self.matched = False
        self.visible = True
        self.animating = False
        self.flip_progress = 0

    def start_flip(self):
        if not self.animating:
            self.animating = True
            self.flip_progress = 0

    def update(self):
        if self.animating:
            self.flip_progress += 0.1
            if self.flip_progress >= 1:
                self.flip_progress = 1
                self.animating = False
                self.flipped = not self.flipped

    def draw(self):
        if not self.visible:
            return

        # Animate flip if animating
        if self.animating:
            progress = self.flip_progress
            scale = abs(1 - 2 * abs(progress - 0.5))
            min_width = 10
            width = max(int(CARD_WIDTH * scale), min_width)
        else:
            width = CARD_WIDTH

        # Center adjust
        x = self.base_x + (CARD_WIDTH - width) // 2

        card_rect = pygame.Rect(x, self.base_y, width, CARD_HEIGHT)

        # Decide color and text
        if self.flipped or self.matched or (self.animating and self.flip_progress >= 0.5):
            color = GREEN
        else:
            color = DARK_BLUE

        pygame.draw.rect(screen, color, card_rect)

        if width > 20:
            if self.flipped or self.matched or (self.animating and self.flip_progress >= 0.5):
                text_surface = font.render(str(self.value), True, BLACK)
            else:
                text_surface = back_font.render("?", True, WHITE)

            screen.blit(
                text_surface,
                (card_rect.x + (width - text_surface.get_width()) // 2,
                 card_rect.y + (CARD_HEIGHT - text_surface.get_height()) // 2)
            )

        pygame.draw.rect(screen, BLACK, card_rect, 2)  # Border

# Generate cards
def generate_cards(num_pairs):
    card_values = list(range(1, num_pairs + 1)) * 2
    random.shuffle(card_values)
    cards = []

    cols = int((num_pairs * 2) ** 0.5)
    rows = (num_pairs * 2 + cols - 1) // cols

    offset_x = (WIDTH - (cols * CARD_WIDTH + (cols - 1) * GAP)) // 2
    offset_y = (HEIGHT - (rows * CARD_HEIGHT + (rows - 1) * GAP)) // 2

    for i in range(rows):
        for j in range(cols):
            if card_values:
                x = offset_x + j * (CARD_WIDTH + GAP)
                y = offset_y + i * (CARD_HEIGHT + GAP)
                value = card_values.pop()
                cards.append(Card(x, y, value))
    return cards

# Main game
def main():
    level_index = 0
    cards = []
    first_card = None
    second_card = None
    delay_timer = 0
    game_over = False
    win_level = False
    finished_game = False
    start_time = 0
    level_time_limit = 15

    def start_level(index):
        nonlocal cards, first_card, second_card, delay_timer, game_over, win_level, start_time, level_time_limit
        level = levels[index]
        cards = generate_cards(level["pairs"])
        first_card = None
        second_card = None
        delay_timer = 0
        game_over = False
        win_level = False
        level_time_limit = level["time"]
        start_time = time.time()

    start_level(level_index)

    running = True
    while running:
        dt = clock.tick(FPS)
        screen.fill(WHITE)
        current_time = pygame.time.get_ticks()
        elapsed = time.time() - start_time
        time_left = max(0, level_time_limit - elapsed)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif (game_over or win_level or finished_game) and event.type == pygame.KEYDOWN:
                if finished_game:
                    level_index = 0
                    finished_game = False
                    start_level(level_index)
                elif game_over:
                    level_index = 0
                    game_over = False
                    start_level(level_index)
                else:
                    level_index += 1
                    if level_index >= len(levels):
                        finished_game = True
                    else:
                        win_level = False
                        start_level(level_index)

            elif event.type == pygame.MOUSEBUTTONDOWN and not delay_timer and not game_over and not win_level and not finished_game:
                pos = pygame.mouse.get_pos()
                for card in cards:
                    rect = pygame.Rect(card.base_x, card.base_y, CARD_WIDTH, CARD_HEIGHT)
                    
                    if card.visible and not card.flipped and not card.animating and rect.collidepoint(pos):
                        pygame.mixer.music.load('sound/flip.mp3')
                        pygame.mixer.music.play()
                        pygame.mixer.music.set_volume(5)
                        card.start_flip()
                        if not first_card:
                            first_card = card
                        elif not second_card:
                            second_card = card
                            delay_timer = current_time + 800

        if not game_over and not win_level and not finished_game and time_left <= 0:
            game_over = True

        if delay_timer and current_time > delay_timer:
            if first_card and second_card:
                if first_card.value == second_card.value:
                    first_card.matched = True
                    second_card.matched = True
                    first_card.visible = False
                    second_card.visible = False
                else:
                    first_card.start_flip()
                    second_card.start_flip()
                first_card = None
                second_card = None
            delay_timer = 0

        for card in cards:
            card.update()
            card.draw()

        if not game_over and not finished_game and all(not card.visible for card in cards):
            win_level = True

        # Display texts
        if not finished_game:
            timer_text = font.render(f" Time Left: {int(time_left)}s", True, BLACK)
            level_text = font.render(f" Level {level_index + 1}", True, BLACK)
            screen.blit(timer_text, (20, 20))
            screen.blit(level_text, (WIDTH - level_text.get_width() - 20, 20))

        if win_level:
            win_text = big_font.render(f" Level {level_index + 1} Complete!", True, GREEN)
            screen.blit(win_text, ((WIDTH - win_text.get_width()) // 2, HEIGHT - 120))
            next_hint = font.render("Press any key for next level", True, BLACK)
            screen.blit(next_hint, ((WIDTH - next_hint.get_width()) // 2, HEIGHT - 60))

        if game_over:
            over_text = big_font.render(" GAME OVER!", True, RED)
            screen.blit(over_text, ((WIDTH - over_text.get_width()) // 2, HEIGHT - 120))
            retry_text = font.render("Press any key to restart", True, BLACK)
            screen.blit(retry_text, ((WIDTH - retry_text.get_width()) // 2, HEIGHT - 60))

        if finished_game:
            final_text = big_font.render(" You Finished The Game!", True, GREEN)
            screen.blit(final_text, ((WIDTH - final_text.get_width()) // 2, HEIGHT // 2 - 50))
            restart_text = font.render("Press any key to restart", True, BLACK)
            screen.blit(restart_text, ((WIDTH - restart_text.get_width()) // 2, HEIGHT // 2 + 20))

        pygame.display.flip()

    pygame.quit()

if __name__ == "__main__":
    main()
