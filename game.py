"""
Snake Game (Pygame) with OOP, growth, collision detection,
dynamic scoreboard, difficulty scaling, restart & pause.

Controls:
  - Arrow keys / WASD: Move snake
  - P: Pause / Unpause
  - R: Restart after game over
  - ESC / Close window: Quit

Requirements:
  pip install pygame
  Python 3.7+
"""

import pygame
import random
import sys
import os

# ----------------------------- Config --------------------------------------
WINDOW_WIDTH = 640
WINDOW_HEIGHT = 480
CELL_SIZE = 20  # grid size
assert WINDOW_WIDTH % CELL_SIZE == 0 and WINDOW_HEIGHT % CELL_SIZE == 0
GRID_WIDTH = WINDOW_WIDTH // CELL_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // CELL_SIZE

# Colors (R,G,B)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
DARK_GRAY = (40, 40, 40)
RED = (200, 30, 30)
GREEN = (50, 200, 50)
BLUE = (60, 120, 200)
YELLOW = (240, 200, 40)

FPS_BASE = 8  # base speed (frames per second)
SPEEDUP_EVERY_N_POINTS = 5  # increase speed every N points
SPEEDUP_INCREMENT = 2  # increase FPS by this amount every milestone
MAX_FPS = 30

HIGHSCORE_FILE = "snake_highscore.txt"
# ---------------------------------------------------------------------------

# --------------------------- Utilities -------------------------------------
def load_highscore():
    try:
        if os.path.exists(HIGHSCORE_FILE):
            with open(HIGHSCORE_FILE, "r") as f:
                return int(f.read().strip() or 0)
    except Exception:
        pass
    return 0

def save_highscore(score):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass
# ---------------------------------------------------------------------------

# ---------------------------- Game Objects ---------------------------------
class Point:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def to_pixels(self):
        return (self.x * CELL_SIZE, self.y * CELL_SIZE)

    def __eq__(self, other):
        return isinstance(other, Point) and self.x == other.x and self.y == other.y

class Food:
    def __init__(self, snake_segments):
        self.position = None
        self.spawn(snake_segments)

    def spawn(self, snake_segments):
        """Place food somewhere not overlapping the snake."""
        while True:
            x = random.randint(0, GRID_WIDTH - 1)
            y = random.randint(0, GRID_HEIGHT - 1)
            p = Point(x, y)
            if p not in snake_segments:
                self.position = p
                return

    def draw(self, surface):
        px, py = self.position.to_pixels()
        rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
        pygame.draw.rect(surface, RED, rect)
        # small highlight
        pygame.draw.rect(surface, YELLOW, rect.inflate(-8, -8))

class Snake:
    def __init__(self):
        # start in center
        cx = GRID_WIDTH // 2
        cy = GRID_HEIGHT // 2
        self.segments = [Point(cx, cy), Point(cx - 1, cy), Point(cx - 2, cy)]
        self.direction = Point(1, 0)  # moving right initially
        self.grow_pending = 0
        self.alive = True

    def head(self):
        return self.segments[0]

    def set_direction(self, dx, dy):
        # Prevent 180-degree turns
        if len(self.segments) > 1:
            next_x = self.segments[1].x
            next_y = self.segments[1].y
            if (self.head().x + dx == next_x) and (self.head().y + dy == next_y):
                return  # ignore reverse
        self.direction = Point(dx, dy)

    def move(self):
        if not self.alive:
            return
        new_x = (self.head().x + self.direction.x)
        new_y = (self.head().y + self.direction.y)
        new_point = Point(new_x, new_y)
        # Insert new head
        self.segments.insert(0, new_point)
        if self.grow_pending > 0:
            self.grow_pending -= 1
        else:
            self.segments.pop()  # remove tail

    def grow(self, n=1):
        self.grow_pending += n

    def check_self_collision(self):
        head = self.head()
        for seg in self.segments[1:]:
            if head == seg:
                self.alive = False
                return True
        return False

    def check_wall_collision(self):
        head = self.head()
        if head.x < 0 or head.x >= GRID_WIDTH or head.y < 0 or head.y >= GRID_HEIGHT:
            self.alive = False
            return True
        return False

    def draw(self, surface):
        for i, seg in enumerate(self.segments):
            px, py = seg.to_pixels()
            rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
            color = GREEN if i == 0 else BLUE
            pygame.draw.rect(surface, color, rect)
            # border
            pygame.draw.rect(surface, DARK_GRAY, rect, 1)

class Scoreboard:
    def __init__(self, font):
        self.score = 0
        self.highscore = load_highscore()
        self.font = font

    def increase(self, amount=1):
        self.score += amount
        if self.score > self.highscore:
            self.highscore = self.score
            save_highscore(self.highscore)

    def reset(self):
        self.score = 0

    def draw(self, surface):
        score_surf = self.font.render(f"Score: {self.score}", True, WHITE)
        high_surf = self.font.render(f"High: {self.highscore}", True, WHITE)
        surface.blit(score_surf, (10, 10))
        surface.blit(high_surf, (10, 10 + score_surf.get_height() + 4))
# ---------------------------------------------------------------------------

# ---------------------------- Main Game Class -------------------------------
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Snake — Smart Edition")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 20)
        self.big_font = pygame.font.SysFont("consolas", 36)
        self.reset_all()

    def reset_all(self):
        self.snake = Snake()
        self.food = Food(self.snake.segments)
        self.scoreboard = Scoreboard(self.font)
        self.paused = False
        self.game_over = False
        self.fps = FPS_BASE
        self.last_move_event = 0  # not using timer events; using clock.tick
        self.note = "Press P to pause, R to restart"
        self.milestones_hit = 0

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_highscore(self.scoreboard.highscore)
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.snake.set_direction(0, -1)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.snake.set_direction(0, 1)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self.snake.set_direction(-1, 0)
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.snake.set_direction(1, 0)
                elif event.key == pygame.K_p:
                    if not self.game_over:
                        self.paused = not self.paused
                elif event.key == pygame.K_r:
                    if self.game_over:
                        self.reset_all()
                elif event.key == pygame.K_ESCAPE:
                    save_highscore(self.scoreboard.highscore)
                    pygame.quit()
                    sys.exit()

    def update(self):
        if self.paused or self.game_over:
            return

        # Move snake
        self.snake.move()

        # Check collisions
        if self.snake.check_self_collision() or self.snake.check_wall_collision():
            self.game_over = True
            self.note = "Game Over! Press R to restart"
            return

        # Check food eaten
        if self.snake.head() == self.food.position:
            self.snake.grow(1)
            self.scoreboard.increase(1)
            self.food.spawn(self.snake.segments)
            # Difficulty scaling
            self._maybe_increase_difficulty()

    def _maybe_increase_difficulty(self):
        # Increase FPS every N points
        milestones = self.scoreboard.score // SPEEDUP_EVERY_N_POINTS
        if milestones > self.milestones_hit:
            self.milestones_hit = milestones
            self.fps = min(MAX_FPS, self.fps + SPEEDUP_INCREMENT)
            # brief visual note
            self.note = f"Speed increased! FPS: {self.fps}"

    def draw_grid(self):
        for x in range(0, WINDOW_WIDTH, CELL_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (x, 0), (x, WINDOW_HEIGHT))
        for y in range(0, WINDOW_HEIGHT, CELL_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (0, y), (WINDOW_WIDTH, y))

    def draw(self):
        self.screen.fill(BLACK)
        # draw grid lightly
        self.draw_grid()
        # draw objects
        self.food.draw(self.screen)
        self.snake.draw(self.screen)
        self.scoreboard.draw(self.screen)

        # draw center note
        note_surf = self.font.render(self.note, True, WHITE)
        note_rect = note_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 20))
        self.screen.blit(note_surf, note_rect)

        if self.paused:
            pa = self.big_font.render("PAUSED", True, YELLOW)
            r = pa.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
            self.screen.blit(pa, r)
        if self.game_over:
            go = self.big_font.render("GAME OVER", True, RED)
            r = go.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 30))
            self.screen.blit(go, r)
            sub = self.font.render("Press R to restart or ESC to quit", True, WHITE)
            subr = sub.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20))
            self.screen.blit(sub, subr)

        pygame.display.flip()

    def run(self):
        while True:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(self.fps)  # control speed

# ---------------------------------------------------------------------------

if __name__ == "__main__":
    Game().run()
