"""
Pacman Game built with Pygame.

Controls:
    Arrow keys / WASD  - Move Pacman
    ESC                - Quit
    ENTER              - Restart after Game Over / Win

Features:
    - Classic maze layout
    - Pellets and power pellets
    - Four ghosts with distinct chase/scatter/frightened AI
    - Score tracking, lives, and level progression
    - Mouth animation for Pacman
    - Frightened (blue) ghost mode after eating a power pellet
"""

import sys
import math
import random
from enum import Enum, auto

import pygame

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TILE = 24
COLS = 28
ROWS = 31
WIDTH = TILE * COLS
HEIGHT = TILE * ROWS + 60  # extra space for HUD

FPS = 60

# Colours
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
YELLOW = (255, 255, 0)
RED = (255, 0, 0)
PINK = (255, 184, 255)
CYAN = (0, 255, 255)
ORANGE = (255, 184, 82)
BLUE = (33, 33, 222)
WALL_COLOUR = (33, 33, 222)
PELLET_COLOUR = (255, 183, 174)
POWER_COLOUR = (255, 183, 174)
FRIGHTENED_COLOUR = (33, 33, 222)
GATE_COLOUR = (255, 184, 255)
GREEN = (0, 255, 0)

MAX_LEVEL = 10

# Per-level difficulty settings: (pacman_speed, ghost_speed, frightened_frames, scatter_frames, chase_frames)
LEVEL_CONFIG = {
    1:  (1, 1, 420, 420, 1200),
    2:  (1, 1, 360, 360, 1200),
    3:  (1, 1, 300, 300, 1260),
    4:  (2, 1, 240, 240, 1320),
    5:  (2, 2, 180, 180, 1380),
    6:  (2, 2, 180, 150, 1440),
    7:  (2, 2, 120, 120, 1500),
    8:  (2, 2, 120, 120, 1560),
    9:  (2, 2,  60,  60, 1620),
    10: (2, 2,  60,  60, 1800),
}

# Maze layout
# 0 = empty, 1 = wall, 2 = pellet, 3 = power pellet, 4 = ghost gate
MAZE_DATA = [
    "1111111111111111111111111111",
    "1222222222222112222222222221",
    "1211112111112112111112111121",
    "1311112111112112111112111131",
    "1211112111112112111112111121",
    "1222222222222222222222222221",
    "1211112112111111211211112121",
    "1211112112111111211211112121",
    "1222222112222112222112222221",
    "1111112111110110111112111111",
    "0000012111110110111112100000",
    "0000012110000000001112100000",
    "0000012110111441101112100000",
    "1111112110100000101112111111",
    "0000002000100000100002000000",
    "1111112110100000101112111111",
    "0000012110111111101112100000",
    "0000012110000000001112100000",
    "0000012110111111011112100000",
    "1111112110111111011112111111",
    "1222222222222112222222222221",
    "1211112111112112111112111121",
    "1211112111112112111112111121",
    "1322112222222002222222112231",
    "1112112112111111211211211121",
    "1112112112111111211211211121",
    "1222222112222112222112222221",
    "1211111111112112111111111121",
    "1211111111112112111111111121",
    "1222222222222222222222222221",
    "1111111111111111111111111111",
]


class Direction(Enum):
    NONE = auto()
    UP = auto()
    DOWN = auto()
    LEFT = auto()
    RIGHT = auto()


DIR_VEC = {
    Direction.NONE: (0, 0),
    Direction.UP: (0, -1),
    Direction.DOWN: (0, 1),
    Direction.LEFT: (-1, 0),
    Direction.RIGHT: (1, 0),
}

OPPOSITE = {
    Direction.NONE: Direction.NONE,
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}


class GhostState(Enum):
    SCATTER = auto()
    CHASE = auto()
    FRIGHTENED = auto()
    EATEN = auto()


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def tile_centre(col, row):
    return col * TILE + TILE // 2, row * TILE + TILE // 2


def pixel_to_tile(x, y):
    return x // TILE, y // TILE


def distance_sq(a, b):
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


# ---------------------------------------------------------------------------
# Maze
# ---------------------------------------------------------------------------

class Maze:
    def __init__(self):
        self.grid = []
        self.total_pellets = 0
        self.reset()

    def reset(self):
        self.grid = []
        self.total_pellets = 0
        for row_str in MAZE_DATA:
            row = [int(ch) for ch in row_str]
            self.grid.append(row)
            self.total_pellets += row.count(2) + row.count(3)

    def is_wall(self, col, row):
        if 0 <= col < COLS and 0 <= row < ROWS:
            return self.grid[row][col] == 1
        return False

    def is_gate(self, col, row):
        if 0 <= col < COLS and 0 <= row < ROWS:
            return self.grid[row][col] == 4
        return False

    def eat(self, col, row):
        if 0 <= col < COLS and 0 <= row < ROWS:
            val = self.grid[row][col]
            if val in (2, 3):
                self.grid[row][col] = 0
                return val
        return 0

    def draw(self, surface):
        for r in range(ROWS):
            for c in range(COLS):
                val = self.grid[r][c]
                x, y = c * TILE, r * TILE
                if val == 1:
                    pygame.draw.rect(surface, WALL_COLOUR, (x + 1, y + 1, TILE - 2, TILE - 2), border_radius=4)
                elif val == 2:
                    cx, cy = tile_centre(c, r)
                    pygame.draw.circle(surface, PELLET_COLOUR, (cx, cy), 2)
                elif val == 3:
                    cx, cy = tile_centre(c, r)
                    pygame.draw.circle(surface, POWER_COLOUR, (cx, cy), 6)
                elif val == 4:
                    pygame.draw.rect(surface, GATE_COLOUR, (x, y + TILE // 2 - 2, TILE, 4))


# ---------------------------------------------------------------------------
# Pacman
# ---------------------------------------------------------------------------

class Pacman:
    START_COL, START_ROW = 13, 23

    def __init__(self):
        self.x, self.y = tile_centre(self.START_COL, self.START_ROW)
        self.direction = Direction.NONE
        self.next_direction = Direction.NONE
        self.speed = 1
        self.mouth_angle = 0.0
        self.mouth_opening = True
        self.lives = 3
        self.score = 0
        self.alive = True

    def reset_position(self):
        self.x, self.y = tile_centre(self.START_COL, self.START_ROW)
        self.direction = Direction.NONE
        self.next_direction = Direction.NONE

    def _can_move(self, direction, maze):
        dx, dy = DIR_VEC[direction]
        nx = self.x + dx * self.speed
        ny = self.y + dy * self.speed

        # check corners of bounding box
        half = TILE // 2 - 2
        corners = [
            (nx - half, ny - half),
            (nx + half, ny - half),
            (nx - half, ny + half),
            (nx + half, ny + half),
        ]
        for cx, cy in corners:
            col, row = cx // TILE, cy // TILE
            if maze.is_wall(col, row) or maze.is_gate(col, row):
                return False
        return True

    def update(self, maze):
        if not self.alive:
            return

        # Try queued direction first
        if self.next_direction != Direction.NONE and self._can_move(self.next_direction, maze):
            self.direction = self.next_direction
            self.next_direction = Direction.NONE

        if self.direction != Direction.NONE and self._can_move(self.direction, maze):
            dx, dy = DIR_VEC[self.direction]
            self.x += dx * self.speed
            self.y += dy * self.speed

        # Tunnel wrap
        if self.x < 0:
            self.x = WIDTH - 1
        elif self.x >= WIDTH:
            self.x = 0

        # Mouth animation
        if self.mouth_opening:
            self.mouth_angle += 3.0
            if self.mouth_angle >= 45.0:
                self.mouth_opening = False
        else:
            self.mouth_angle -= 3.0
            if self.mouth_angle <= 0.0:
                self.mouth_opening = True

    def draw(self, surface):
        if not self.alive:
            return

        angle_map = {
            Direction.NONE: 0,
            Direction.RIGHT: 0,
            Direction.UP: 90,
            Direction.LEFT: 180,
            Direction.DOWN: 270,
        }
        base = angle_map[self.direction]
        mouth_rad = math.radians(self.mouth_angle)

        start_angle = math.radians(base) + mouth_rad
        end_angle = math.radians(base + 360) - mouth_rad

        points = [(self.x, self.y)]
        steps = 30
        for i in range(steps + 1):
            a = start_angle + (end_angle - start_angle) * i / steps
            px = self.x + int(TILE // 2 * math.cos(a))
            py = self.y - int(TILE // 2 * math.sin(a))
            points.append((px, py))
        if len(points) > 2:
            pygame.draw.polygon(surface, YELLOW, points)


# ---------------------------------------------------------------------------
# Ghost
# ---------------------------------------------------------------------------

class Ghost:
    SCATTER_TARGETS = {
        "blinky": (COLS - 3, 0),
        "pinky": (2, 0),
        "inky": (COLS - 1, ROWS - 1),
        "clyde": (0, ROWS - 1),
    }
    COLOURS = {
        "blinky": RED,
        "pinky": PINK,
        "inky": CYAN,
        "clyde": ORANGE,
    }
    START_POSITIONS = {
        "blinky": (13, 11),
        "pinky": (13, 14),
        "inky": (11, 14),
        "clyde": (15, 14),
    }

    def __init__(self, name):
        self.name = name
        sc, sr = self.START_POSITIONS[name]
        self.x, self.y = tile_centre(sc, sr)
        self.start_x, self.start_y = self.x, self.y
        self.direction = Direction.UP if name == "blinky" else Direction.DOWN
        self.speed = 1
        self.base_speed = 1
        self.state = GhostState.SCATTER
        self.frightened_timer = 0
        self.colour = self.COLOURS[name]
        self.release_timer = {"blinky": 0, "pinky": 120, "inky": 240, "clyde": 360}[name]
        self.released = name == "blinky"
        self.mode_timer = 0
        self.scatter_length = 420
        self.chase_length = 1200

    def reset_position(self):
        self.x, self.y = self.start_x, self.start_y
        self.direction = Direction.UP if self.name == "blinky" else Direction.DOWN
        self.state = GhostState.SCATTER
        self.frightened_timer = 0
        self.mode_timer = 0
        self.released = self.name == "blinky"
        self.release_timer = {"blinky": 0, "pinky": 120, "inky": 240, "clyde": 360}[self.name]

    def _can_move_ghost(self, direction, maze):
        dx, dy = DIR_VEC[direction]
        nx = self.x + dx * self.speed
        ny = self.y + dy * self.speed
        half = TILE // 2 - 2
        corners = [
            (nx - half, ny - half),
            (nx + half, ny - half),
            (nx - half, ny + half),
            (nx + half, ny + half),
        ]
        for cx, cy in corners:
            col, row = cx // TILE, cy // TILE
            if maze.is_wall(col, row):
                return False
            if maze.is_gate(col, row) and self.state not in (GhostState.EATEN,):
                if self.released and direction == Direction.DOWN:
                    return False
                if self.released and direction != Direction.UP:
                    return False
        return True

    def _get_target(self, pacman, blinky_pos):
        if self.state == GhostState.SCATTER:
            return self.SCATTER_TARGETS[self.name]
        if self.state == GhostState.FRIGHTENED:
            return (random.randint(0, COLS - 1), random.randint(0, ROWS - 1))
        if self.state == GhostState.EATEN:
            return self.START_POSITIONS[self.name]

        # CHASE mode
        px, py = pixel_to_tile(pacman.x, pacman.y)
        if self.name == "blinky":
            return (px, py)
        elif self.name == "pinky":
            dx, dy = DIR_VEC[pacman.direction]
            return (px + dx * 4, py + dy * 4)
        elif self.name == "inky":
            dx, dy = DIR_VEC[pacman.direction]
            ax, ay = px + dx * 2, py + dy * 2
            bx, by = blinky_pos
            return (ax + (ax - bx), ay + (ay - by))
        else:  # clyde
            dist = distance_sq((px, py), pixel_to_tile(self.x, self.y))
            if dist > 64:
                return (px, py)
            return self.SCATTER_TARGETS[self.name]

    def update(self, maze, pacman, blinky_pos):
        if not self.released:
            self.release_timer -= 1
            if self.release_timer <= 0:
                self.released = True
                self.x, self.y = tile_centre(13, 11)
                self.direction = Direction.LEFT
            return

        # Mode timer
        self.mode_timer += 1
        if self.state == GhostState.FRIGHTENED:
            self.frightened_timer -= 1
            if self.frightened_timer <= 0:
                self.state = GhostState.SCATTER
                self.mode_timer = 0
        elif self.state == GhostState.EATEN:
            sp = self.START_POSITIONS[self.name]
            if pixel_to_tile(self.x, self.y) == sp:
                self.state = GhostState.SCATTER
                self.mode_timer = 0
        elif self.state == GhostState.SCATTER:
            if self.mode_timer >= self.scatter_length:
                self.state = GhostState.CHASE
                self.mode_timer = 0
        elif self.state == GhostState.CHASE:
            if self.mode_timer >= self.chase_length:
                self.state = GhostState.SCATTER
                self.mode_timer = 0

        target = self._get_target(pacman, blinky_pos)
        cur_tile = pixel_to_tile(self.x, self.y)
        cx, cy = tile_centre(cur_tile[0], cur_tile[1])

        speed = self.speed
        if self.state == GhostState.FRIGHTENED:
            speed = max(1, self.speed - 1)
        elif self.state == GhostState.EATEN:
            speed = max(self.speed, 2)

        # At tile centre, choose direction
        if abs(self.x - cx) <= speed and abs(self.y - cy) <= speed:
            self.x, self.y = cx, cy
            possible = []
            for d in [Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT]:
                if d == OPPOSITE[self.direction]:
                    if self.state != GhostState.FRIGHTENED:
                        continue
                if self._can_move_ghost(d, maze):
                    dx, dy = DIR_VEC[d]
                    next_tile = (cur_tile[0] + dx, cur_tile[1] + dy)
                    possible.append((d, distance_sq(next_tile, target)))

            if possible:
                if self.state == GhostState.FRIGHTENED:
                    self.direction = random.choice(possible)[0]
                else:
                    possible.sort(key=lambda p: p[1])
                    self.direction = possible[0][0]

        dx, dy = DIR_VEC[self.direction]
        nx, ny = self.x + dx * speed, self.y + dy * speed

        # Tunnel wrap
        if nx < 0:
            nx = WIDTH - 1
        elif nx >= WIDTH:
            nx = 0

        half = TILE // 2 - 2
        blocked = False
        for ccx, ccy in [(nx - half, ny - half), (nx + half, ny - half),
                         (nx - half, ny + half), (nx + half, ny + half)]:
            col, row = ccx // TILE, ccy // TILE
            if maze.is_wall(col, row):
                blocked = True
                break
        if not blocked:
            self.x, self.y = nx, ny

    def make_frightened(self, duration=420):
        if self.state != GhostState.EATEN:
            self.state = GhostState.FRIGHTENED
            self.frightened_timer = duration
            self.direction = OPPOSITE[self.direction]

    def draw(self, surface):
        if self.state == GhostState.EATEN:
            # draw eyes only
            pygame.draw.circle(surface, WHITE, (self.x - 4, self.y - 2), 4)
            pygame.draw.circle(surface, WHITE, (self.x + 4, self.y - 2), 4)
            pygame.draw.circle(surface, BLUE, (self.x - 4, self.y - 2), 2)
            pygame.draw.circle(surface, BLUE, (self.x + 4, self.y - 2), 2)
            return

        colour = FRIGHTENED_COLOUR if self.state == GhostState.FRIGHTENED else self.colour

        # Ghost body
        body_rect = pygame.Rect(self.x - TILE // 2, self.y - TILE // 2, TILE, TILE)
        pygame.draw.rect(surface, colour, body_rect, border_top_left_radius=8, border_top_right_radius=8)

        # Wavy bottom
        wave_y = self.y + TILE // 2
        for i in range(3):
            bx = self.x - TILE // 2 + i * (TILE // 3)
            pygame.draw.circle(surface, colour, (bx + TILE // 6, wave_y), TILE // 6)

        # Eyes
        eye_colour = WHITE
        pupil_colour = BLUE if self.state == GhostState.FRIGHTENED else BLUE
        pygame.draw.circle(surface, eye_colour, (self.x - 4, self.y - 3), 4)
        pygame.draw.circle(surface, eye_colour, (self.x + 4, self.y - 3), 4)

        dx, dy = DIR_VEC[self.direction]
        pygame.draw.circle(surface, pupil_colour, (self.x - 4 + dx * 2, self.y - 3 + dy * 2), 2)
        pygame.draw.circle(surface, pupil_colour, (self.x + 4 + dx * 2, self.y - 3 + dy * 2), 2)

        if self.state == GhostState.FRIGHTENED:
            # frown
            mouth_points = []
            for i in range(5):
                mx = self.x - 5 + i * 3
                my = self.y + 4 + (2 if i % 2 == 0 else 0)
                mouth_points.append((mx, my))
            if len(mouth_points) >= 2:
                pygame.draw.lines(surface, WHITE, False, mouth_points, 1)


# ---------------------------------------------------------------------------
# Game
# ---------------------------------------------------------------------------

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Pacman")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 20, bold=True)
        self.big_font = pygame.font.SysFont("arial", 40, bold=True)
        self.maze = Maze()
        self.pacman = Pacman()
        self.ghosts = [Ghost(n) for n in ("blinky", "pinky", "inky", "clyde")]
        self.pellets_eaten = 0
        self.level = 1
        self.game_over = False
        self.won = False
        self.ghost_eat_score = 200
        self.level_transition = False
        self.transition_timer = 0
        self._apply_level_config()

    def _apply_level_config(self):
        lvl = min(self.level, MAX_LEVEL)
        pac_spd, ghost_spd, fright, scatter, chase = LEVEL_CONFIG[lvl]
        self.pacman.speed = pac_spd
        self.frightened_duration = fright
        for g in self.ghosts:
            g.speed = ghost_spd
            g.base_speed = ghost_spd
            g.scatter_length = scatter
            g.chase_length = chase

    def _reset_level(self):
        self.maze.reset()
        self.pacman.reset_position()
        for g in self.ghosts:
            g.reset_position()
        self.pellets_eaten = 0
        self.ghost_eat_score = 200
        self._apply_level_config()

    def _handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if self.game_over or self.won:
                    if event.key == pygame.K_RETURN:
                        self.__init__()
                    continue
                if event.key in (pygame.K_UP, pygame.K_w):
                    self.pacman.next_direction = Direction.UP
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    self.pacman.next_direction = Direction.DOWN
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    self.pacman.next_direction = Direction.LEFT
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.pacman.next_direction = Direction.RIGHT
        return True

    def _update(self):
        if self.game_over or self.won:
            return

        if self.level_transition:
            self.transition_timer -= 1
            if self.transition_timer <= 0:
                self.level += 1
                self.level_transition = False
                self._reset_level()
            return

        self.pacman.update(self.maze)

        # Eat pellets
        col, row = pixel_to_tile(self.pacman.x, self.pacman.y)
        eaten = self.maze.eat(col, row)
        if eaten == 2:
            self.pacman.score += 10
            self.pellets_eaten += 1
        elif eaten == 3:
            self.pacman.score += 50
            self.pellets_eaten += 1
            self.ghost_eat_score = 200
            for g in self.ghosts:
                g.make_frightened(self.frightened_duration)

        # Check level complete
        if self.pellets_eaten >= self.maze.total_pellets:
            if self.level >= MAX_LEVEL:
                self.won = True
            else:
                self.level_transition = True
                self.transition_timer = 180  # 3 seconds
            return

        # Update ghosts
        blinky_pos = pixel_to_tile(self.ghosts[0].x, self.ghosts[0].y)
        for g in self.ghosts:
            g.update(self.maze, self.pacman, blinky_pos)

        # Collision detection
        for g in self.ghosts:
            if not g.released:
                continue
            dist = distance_sq((self.pacman.x, self.pacman.y), (g.x, g.y))
            if dist < (TILE * 0.8) ** 2:
                if g.state == GhostState.FRIGHTENED:
                    g.state = GhostState.EATEN
                    self.pacman.score += self.ghost_eat_score
                    self.ghost_eat_score *= 2
                elif g.state != GhostState.EATEN:
                    self.pacman.lives -= 1
                    if self.pacman.lives <= 0:
                        self.game_over = True
                        self.pacman.alive = False
                    else:
                        self.pacman.reset_position()
                        for gg in self.ghosts:
                            gg.reset_position()

    def _draw_hud(self):
        y = TILE * ROWS + 5
        score_text = self.font.render(f"Score: {self.pacman.score}", True, WHITE)
        self.screen.blit(score_text, (10, y))

        level_text = self.font.render(f"Level: {self.level}", True, WHITE)
        self.screen.blit(level_text, (WIDTH // 2 - level_text.get_width() // 2, y))

        # Draw lives as small pacmans
        for i in range(self.pacman.lives):
            lx = WIDTH - 30 - i * 25
            ly = y + 10
            pygame.draw.circle(self.screen, YELLOW, (lx, ly), 8)

    def _draw(self):
        self.screen.fill(BLACK)
        self.maze.draw(self.screen)
        self.pacman.draw(self.screen)
        for g in self.ghosts:
            g.draw(self.screen)
        self._draw_hud()

        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            text = self.big_font.render("GAME OVER", True, RED)
            self.screen.blit(text, (WIDTH // 2 - text.get_width() // 2,
                                    HEIGHT // 2 - text.get_height() // 2 - 20))
            sub = self.font.render(f"Score: {self.pacman.score}  |  Press ENTER to restart", True, WHITE)
            self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2,
                                   HEIGHT // 2 + 20))

        if self.level_transition:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            self.screen.blit(overlay, (0, 0))
            text = self.big_font.render(f"LEVEL {self.level} COMPLETE!", True, GREEN)
            self.screen.blit(text, (WIDTH // 2 - text.get_width() // 2,
                                    HEIGHT // 2 - text.get_height() // 2 - 30))
            next_text = self.font.render(f"Get ready for Level {self.level + 1}...", True, WHITE)
            self.screen.blit(next_text, (WIDTH // 2 - next_text.get_width() // 2,
                                         HEIGHT // 2 + 10))

        if self.won:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            text = self.big_font.render("YOU WIN!", True, YELLOW)
            self.screen.blit(text, (WIDTH // 2 - text.get_width() // 2,
                                    HEIGHT // 2 - text.get_height() // 2 - 20))
            sub = self.font.render(f"Score: {self.pacman.score}  |  Press ENTER to restart", True, WHITE)
            self.screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2,
                                   HEIGHT // 2 + 20))

        pygame.display.flip()

    def run(self):
        running = True
        while running:
            running = self._handle_input()
            self._update()
            self._draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    game = Game()
    game.run()
