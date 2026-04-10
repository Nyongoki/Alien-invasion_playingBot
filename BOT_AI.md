# Bot AI Overview

## Modes

The bot runs a tactical mode selector each frame:

- farm: prioritize efficient clearing and value
- defend: prioritize invasion prevention
- evade: prioritize survival and lane safety

Mode transitions are dynamic and based on live threat scoring.

## Main Decision Flow

1. Estimate danger from enemy density and depth
2. Detect frontline threat in defended territory
3. Select mode (farm, defend, evade)
4. Choose attack target using threat scoring and interception
5. Optionally chase power-ups when safe and worthwhile
6. Move to target lane and fire when alignment is acceptable

In autoplay mode, completed runs can auto-restart for continuous training or benchmarking.

## Target Selection

Target scoring combines:

- depth into player territory
- lane relevance to ship position
- frontline bonus for near-invasion enemies
- health penalty
- predicted interception alignment
- ETA urgency to territory line

The bot strongly prioritizes invasion prevention when frontline enemies approach the defended zone.

It now also computes per-lane frontline pressure (left, center, right) and can override single-target focus to defend the most threatened corridor.

When both flanks are hot, it applies dual-flank handling so one side does not get ignored while the bot tunnels on the other.

The bot uses a short lock window to reduce jitter from rapid target switching.

## Predictive Aiming

The bot estimates where an alien will be when a bullet reaches it:

- bullet travel frames from vertical distance and bullet speed
- alien horizontal speed by enemy type and movement pattern
- future x-position prediction for movement and firing checks

This is especially important for zigzag and fast waves.

The bot uses interception-style aiming: it predicts where the alien will be at bullet arrival time.

## Power-Up Policy

- Collect power-ups opportunistically
- Avoid long unsafe detours during high threat
- Shift toward attack priority when enemy count or frontline pressure is high
- In autoplay mode, a run can end and restart if power-up resources remain depleted for a configured grace period

## Tuning Knobs

Most useful constants are in `AlienInvasion.__init__`:

- chase distance and lane margins
- danger thresholds
- firing lane thresholds
- target lock duration
- predictive lead factor
- mode thresholds and territory threat settings
- autoplay restart delay and power-up depletion grace window

## Known Limits

- The bot is heuristic, not planning with full search
- Extreme late-game patterns may still need threshold tuning

## Deep Math Reference

- Full formulas and tuning notes: [BOT_MATH.md](BOT_MATH.md)

## Run History Output

Autoplay writes persistent history for later inspection:

- [autoplay_history.md](autoplay_history.md): sorted leaderboard view
- [autoplay_history.json](autoplay_history.json): full structured records
