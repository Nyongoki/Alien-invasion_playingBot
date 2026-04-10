# Bot Math Reference

This document explains the exact math used by the bot in [alien_invasion.py](alien_invasion.py).

## 1. Symbols and Units

- `x`, `y`: pixel coordinates
- `H`: screen height (`settings.screen_height`)
- `W`: screen width (`settings.screen_width`)
- `S`: ship center x (`ship.rect.centerx`)
- `b`: alien bottom y (`alien.rect.bottom`)
- `cx`: alien center x (`alien.rect.centerx`)
- `v_b`: bullet speed (`settings.bullet_speed`) in pixels/frame
- `v_x`: estimated alien horizontal speed in pixels/frame

The game loop runs at about 60 FPS, so 1 frame is about 16.7 ms.

## 2. Predictive Aiming

### 2.1 Bullet Travel Time in Frames

For each alien:

$$
\text{vertical\_distance} = \max(\text{ship.top} - b,\; 0)
$$

$$
\text{travel\_frames} = \frac{\text{vertical\_distance}}{\max(v_b,\;0.1)}
$$

### 2.2 Predicted Alien X at Bullet Arrival

Frames are clamped:

$$
f = \text{clamp}(\text{travel\_frames},\;0,\;180)
$$

Predicted x:

$$
x_{pred} = cx + v_x \cdot f \cdot \text{bot\_lead\_factor}
$$

Then clamped to stay on screen:

$$
x_{aim} = \text{clamp}(x_{pred},\; \tfrac{w_{alien}}{2},\; W-\tfrac{w_{alien}}{2})
$$

This is the aim point used for movement and fire checks.

### 2.3 Horizontal Velocity Model by Alien Type

- Normal/tank/swift style drift:

$$
v_x = (\text{alien\_speed} \cdot \text{speed\_multiplier}) \cdot \text{fleet\_direction}
$$

- Boss alien:

$$
v_x = (\text{alien\_speed} \cdot \text{speed\_multiplier}) \cdot \text{boss\_direction}
$$

- Boss wave guards:

$$
v_x = (\text{alien\_speed} \cdot \text{speed\_multiplier}) \cdot \text{local\_direction}
$$

- Zigzag alien:

$$
v_x = \underbrace{(\text{alien\_speed} \cdot \text{speed\_multiplier}) \cdot \text{fleet\_direction}}_{\text{drift}}
+ \underbrace{\left(\frac{\text{zigzag\_amplitude}}{10.8}\right)\cos\left(\frac{t_{ms}}{180}+\text{zigzag\_phase}\right)}_{\text{oscillation estimate}}
$$

## 3. Danger and Mode Selection

### 3.1 Global Danger Ratio

Let `n = number of aliens` and `avg_bottom = average alien bottom`.

$$
\text{density\_score} = \min\left(\frac{n}{24},\;1\right)
$$

$$
\text{depth\_score} = \min\left(\frac{\text{avg\_bottom}}{H},\;1\right)
$$

$$
\text{danger\_ratio} = 0.45\cdot\text{density\_score} + 0.55\cdot\text{depth\_score}
$$

### 3.2 Mode Logic

- `evade` if both:
  - `danger_ratio >= bot_evade_danger_threshold`
  - frontline threat is true
- `defend` if either:
  - frontline threat is true
  - `danger_ratio >= bot_defend_danger_threshold`
- else `farm`

Frontline threat is true if any alien satisfies at least one:

1. `alien.bottom >= H * territory_ratio`
2. `alien.bottom >= H * bot_frontline_any_lane_depth_ratio`
3. `alien.bottom >= H * 0.62` and `|alien.centerx - ship_center| <= frontline_lane_margin`

## 4. Threat Score per Alien

The core threat score used inside target scoring:

$$
\text{depth\_ratio} = \min\left(\frac{b}{H},\;1\right)
$$

$$
\text{lane\_distance} = |x_{pred} - S|
$$

$$
\text{lane\_score} = \max(0,\;240-\text{lane\_distance})\cdot\text{lane\_weight}
$$

$$
\text{threat} = \text{depth\_ratio}\cdot\text{depth\_weight} + \text{lane\_score}
$$

Then bonuses/penalties:

- If `b >= frontline_y`:

$$
\text{threat} += \text{frontline\_bonus} + (b-frontline_y)\cdot 2.2
$$

- If near ship lane and deep:

$$
\text{if } \text{lane\_distance} \le \text{frontline\_lane\_margin} \text{ and } b\ge0.62H,\;\text{threat} += \text{proximity\_bonus}
$$

- Health penalty:

$$
\text{threat} -= \text{alien.health}\cdot\text{health\_penalty}
$$

Wave styles modify these profile weights (`depth_weight`, `lane_weight`, `frontline_bonus`, `health_penalty`).

## 5. Time-to-Territory Urgency (ETA)

Territory line:

$$
frontline_y = H\cdot territory\_ratio
$$

If `b >= frontline_y`, ETA is `0`.

Otherwise:

$$
y_{dist} = frontline_y - b
$$

$$
step\_frames = \max\left(\frac{W}{\max(|v_x|,0.2)},\;1\right)
$$

$$
descent\_rate = \frac{fleet\_drop\_speed}{step\_frames}
$$

$$
\text{eta\_frames} =
\begin{cases}
9999 & \text{if } descent\_rate \le 0\\
\frac{y_{dist}}{descent\_rate} & \text{otherwise}
\end{cases}
$$

Urgency term:

$$
\text{eta\_urgency} = \max(0,\;bot\_eta\_critical\_frames - \text{eta\_frames})\cdot1.9
$$

In `evade`, this urgency is scaled by `0.6`.

## 6. Final Candidate Score (Target Selection)

Shared terms:

- `alignment_penalty = lane_distance * 1.08` in `farm`
- `alignment_penalty = lane_distance * 0.9` in `defend` or `evade`
- `health_penalty = alien.health * 8`

In `evade`:

$$
alignment\_penalty \leftarrow alignment\_penalty \cdot 1.2
$$

### 6.1 Legacy Path (Wave <= 6)

If `wave < bot_frontline_priority_enabled_wave` (currently 7):

$$
score = threat + eta\_urgency - alignment\_penalty - health\_penalty
$$

### 6.2 Frontline Path (Wave >= 7)

Front-row bonus:

- Let `front_bottom = max(bottom of all aliens)`
- Let `front_band = max(18, alien.height)`
- If `alien.bottom >= front_bottom - front_band`, then:

$$
front\_row\_bonus = bot\_frontline\_row\_bonus + \min\left(\frac{b}{H},1\right)\cdot95
$$

Defend tweak:

$$
alignment\_penalty \leftarrow alignment\_penalty\cdot0.82 \quad (\text{defend only})
$$

Final:

$$
score = threat + eta\_urgency + front\_row\_bonus - alignment\_penalty - health\_penalty
$$

Lane-priority add-ons (both paths):

$$
score += \max(0,\;170-|x_{aim}-x_{priority}|)\cdot0.9
$$

If target is in priority lane index:

$$
score += bot\_lane\_priority\_bonus
$$

The bot picks the alien with maximum `score`.

## 7. Lane Pressure and Frontline Overrides

Three lane centers are fixed:

- left: `0.23W`
- center: `0.50W`
- right: `0.77W`

### 7.1 Lane Pressure Contribution

Depth cutoff:

$$
depth\_cutoff = H\cdot depth\_ratio
$$

Where `depth_ratio = bot_lane_pressure_depth_ratio`, and from wave 7+:

$$
depth\_ratio = \max(0.5,\;bot\_lane\_pressure\_depth\_ratio-0.05)
$$

For each alien with `b >= depth_cutoff`:

$$
depth\_factor = 1 + \frac{b-depth\_cutoff}{H}
$$

Primary pressure to nearest lane:

$$
P_{primary} = \max(0,\;170-d_{nearest})\cdot depth\_factor
$$

Neighbor bleed:

$$
P_{bleed} = \max(0,\;70-d_{neighbor})\cdot depth\_factor\cdot0.35
$$

### 7.2 Frontline Lane Override (Wave >= 7)

For each lane, compute `lane_max_bottom`.

Pick the lead lane `i` with largest `lane_max_bottom`.

Override to lane `i` only if both:

1. `lane_max_bottom[i] >= H * bot_frontline_lane_override_depth_ratio`
2. `lane_max_bottom[i] - second_best_bottom >= bot_frontline_lane_override_margin_px`

If override triggers, that lane is forced as priority lane.

## 8. Symmetry and Flank Logic

If lane pressure is high enough, these checks apply:

- dual flank if left and right both exceed `bot_lane_dual_flank_threshold`
- center penalty: `adjusted_center = max(0, center - bot_center_lane_penalty)`
- flank override condition:

$$
best\_flank \ge bot\_lane\_priority\_min\_score
\quad\text{and}\quad
best\_flank \ge adjusted\_center\cdot bot\_flank\_override\_ratio
$$

When both flanks are hot and close (`|left-right| <= 45`), bot picks the flank farther from current ship x to reduce blind spots.

## 9. Fire Decision Math

Base lane threshold:

$$
wave\_bonus = \min(2\cdot(wave-1),\;10)
$$

- If rapid fire active: `lane_threshold = bot_rapid_fire_lane_threshold`
- Else: `lane_threshold = bot_base_fire_lane_threshold + wave_bonus`
- Add runtime bonus (`fire_lane_bonus` in late game)

Mode offsets:

- `defend`: `+6`
- `evade`: `-8`

Fire if:

$$
|x_{aim}-S| \le lane\_threshold
$$

Fallback fire: if any alien above ship with `|predicted_x - S| <= 46`, fire.

## 10. Movement Math

Target x is selected from attack, power-up, or safest lane policy.

Dead-zone movement controller:

$$
dx = target_x - S
$$

- move left if `dx < -14`
- move right if `dx > 14`
- otherwise hold lane

Safest lane sampling uses candidate x positions and risk function:

$$
risk(x) = \sum \text{alien\_proximity\_risk}(x) + 0.08\cdot|x-S|
$$

with proximity terms:

- if deep alien (`b >= 0.58H`) and distance `< 85`: add `100 - distance`
- else if distance `< 150`: add `20`

Bot picks the candidate with minimum `risk(x)`.

## 11. Target Lock (Anti-Jitter)

After selecting a target, lock lasts:

$$
lock\_until = now + target\_lock\_ms
$$

If locked target is still alive and lock active, bot keeps it, unless in defend/evade with lane priority and:

$$
|x_{locked} - x_{priority}| > bot\_lane\_switch\_threshold
$$

Then lock is broken early.

## 12. Practical Tuning Notes

If you want more side aggression:

- increase `bot_lane_priority_bonus`
- decrease `bot_center_lane_penalty`
- decrease `bot_frontline_lane_override_margin_px`

If you want fewer risky commits:

- increase `bot_defend_danger_threshold`
- increase `bot_lane_switch_threshold`
- reduce `bot_frontline_row_bonus`

If you want stronger anti-invasion behavior:

- lower `bot_territory_ratio` (or late variant)
- increase `bot_eta_critical_frames`
- increase `bot_frontline_any_lane_depth_ratio`

## 13. Where to Read in Code

Main logic location:

- [_run_autopilot](alien_invasion.py#L238)
- [_score_attack_candidate](alien_invasion.py#L457)
- [_get_priority_lane](alien_invasion.py#L510)
- [_compute_lane_pressures](alien_invasion.py#L588)
- [_get_alien_threat_score](alien_invasion.py#L767)
- [_bot_should_fire](alien_invasion.py#L316)
