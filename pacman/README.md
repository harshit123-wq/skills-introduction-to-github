# Pacman Game

A classic Pacman game built with Python and Pygame.

![Pacman](https://upload.wikimedia.org/wikipedia/commons/thumb/0/06/Pac-Man_Cutscene.svg/220px-Pac-Man_Cutscene.svg.png)

## Features

- Classic maze layout with walls, pellets, and power pellets
- Four ghosts (Blinky, Pinky, Inky, Clyde) with distinct AI behaviours:
  - **Blinky (Red)**: Directly chases Pacman
  - **Pinky (Pink)**: Targets 4 tiles ahead of Pacman
  - **Inky (Cyan)**: Uses Blinky's position to calculate its target
  - **Clyde (Orange)**: Chases when far, scatters when close
- Ghost modes: Scatter, Chase, Frightened, and Eaten
- Mouth animation for Pacman
- Score tracking, lives system, and 10 levels of increasing difficulty
- Each level ramps up ghost speed, reduces frightened duration, and adjusts scatter/chase timing
- "Level Complete" transition screen between levels
- Tunnel wrapping on both sides of the maze
- Power pellets turn ghosts blue (frightened mode) — eat them for bonus points!

## Controls

| Key | Action |
|-----|--------|
| Arrow Keys / WASD | Move Pacman |
| ESC | Quit |
| ENTER | Restart after Game Over or Win |

## How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Run the game
python pacman.py
```

## Scoring

| Item | Points |
|------|--------|
| Pellet | 10 |
| Power Pellet | 50 |
| 1st Ghost (frightened) | 200 |
| 2nd Ghost (frightened) | 400 |
| 3rd Ghost (frightened) | 800 |
| 4th Ghost (frightened) | 1600 |

## Requirements

- Python 3.7+
- Pygame 2.0+
