# Development Notes

## Run Checks

Compile check:

```bash
python -m py_compile alien_invasion.py auto_play.py
```

Run game:

```bash
python alien_invasion.py
```

Run autoplay:

```bash
python auto_play.py
```

## Code Structure

- Main orchestration: `alien_invasion.py`
- Data/settings: `settings.py`, `game_stats.py`
- Rendering/UI: `scoreboard.py`, `button.py`
- Entities: `ship.py`, `alien.py`, `bullet.py`, `powerup.py`

## Typical Tuning Workflow

1. Change bot constants in `alien_invasion.py`
2. Compile-check
3. Run 3-5 autoplay sessions
4. Record wave reached, deaths, and power-up behavior
5. Repeat with small adjustments only

## Suggested Metrics

- Highest wave reached
- Average lives remaining
- Time spent in defend/evade pressure
- Shot effectiveness in zigzag waves
- Power-up collection ratio by type

## Recommended Next Improvements

- Add debug overlay for bot mode and target score
- Add profile presets (aggressive, balanced, survival)
- Add run summary logging for objective comparison
