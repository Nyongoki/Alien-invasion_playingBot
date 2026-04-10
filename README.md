# Alien Invasion - Enhanced Edition

A pygame arcade shooter with wave variety, boss rounds, power-ups, combo scoring, and an advanced autopilot bot.

## Features

- Multiple wave styles: normal, swift, tank, zigzag
- Boss rounds every few waves
- Power-ups: rapid fire and shield
- Combo scoring with multipliers
- Play button and HUD with level, wave, score, and lives
- Built-in bot toggle and standalone autoplay launcher
- Autoplay self-restart for continuous benchmark runs
- Persistent run leaderboard sorted by highest level, then score

## Requirements

- Python 3.10+
- pygame

## Quick Start

1. Install pygame:

```bash
pip install pygame
```

2. Run manual mode:

```bash
python alien_invasion.py
```

3. Run autoplay mode:

```bash
python auto_play.py
```

## Autoplay Analytics

Autoplay mode can run continuously and records completed runs automatically.

- Ranked leaderboard: [autoplay_history.md](autoplay_history.md)
- Raw machine-readable data: [autoplay_history.json](autoplay_history.json)

Ranking order:

1. Highest level first
2. Highest score second

## Controls

- Left Arrow: Move left
- Right Arrow: Move right
- Space: Fire
- B: Toggle bot on or off
- Q: Quit
- Mouse Click on Play: Start game

## Project Files

- `alien_invasion.py`: Main game loop and AI behavior
- `settings.py`: Static and dynamic gameplay settings
- `alien.py`: Enemy classes and movement logic
- `ship.py`: Player ship object
- `bullet.py`: Bullet behavior
- `powerup.py`: Falling power-up pickups
- `scoreboard.py`: HUD rendering
- `game_stats.py`: Runtime stats
- `button.py`: Play button
- `auto_play.py`: Standalone autoplay entry

## Documentation

- [GAMEPLAY.md](GAMEPLAY.md)
- [BOT_AI.md](BOT_AI.md)
- [BOT_MATH.md](BOT_MATH.md)
- [DEVELOPMENT.md](DEVELOPMENT.md)
"# Alien-invasion_playingBot"  
