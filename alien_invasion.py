import math
import random
import sys
import json
from datetime import datetime
from pathlib import Path
from time import sleep

import pygame

from settings import Settings
from game_stats import GameStats
from scoreboard import Scoreboard
from button import Button
from ship import Ship
from bullet import Bullet
from alien import Alien
from powerup import PowerUp


class AlienInvasion:
    """Overall class to manage game assets and behavior."""

    def __init__(self):
        """Initialize the game, and create game resources."""
        pygame.init()
        self.clock = pygame.time.Clock()
        self.settings = Settings()

        self.screen = pygame.display.set_mode(
            (self.settings.screen_width, self.settings.screen_height))
        pygame.display.set_caption("Alien Invasion")

        # Create an instance to store game statistics.
        self.stats = GameStats(self)
        self.sb = Scoreboard(self)

        self.ship = Ship(self)
        self.bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()
        self.powerups = pygame.sprite.Group()

        # Start Alien Invasion in an inactive state.
        self.game_active = False

        # Make the Play button.
        self.play_button = Button(self, "Play")

        # Input and firing state.
        self.space_pressed = False
        self.last_shot_time = 0

        # Built-in autopilot state.
        self.bot_enabled = False
        self.bot_chase_distance_px = 180
        self.bot_powerup_lane_margin = 85
        self.bot_ship_lane_margin = 95
        self.bot_powerup_danger_cutoff = 0.72
        self.bot_ship_danger_cutoff = 0.76
        self.bot_shield_danger_threshold = 0.62
        self.bot_base_fire_lane_threshold = 50
        self.bot_rapid_fire_lane_threshold = 62
        self.bot_lead_factor = 1.05
        self.bot_attack_priority_alien_count = 9
        self.bot_target_lock_ms = 300
        self.bot_locked_target = None
        self.bot_target_lock_until = 0
        self.bot_territory_ratio = 0.70
        self.bot_frontline_lane_margin = 110
        self.bot_defend_danger_threshold = 0.62
        self.bot_evade_danger_threshold = 0.82
        self.bot_eta_critical_frames = 140
        self.bot_lane_switch_threshold = 120
        self.bot_lane_pressure_depth_ratio = 0.58
        self.bot_lane_priority_min_score = 190
        self.bot_lane_dual_flank_threshold = 240
        self.bot_lane_priority_bonus = 115
        self.bot_lane_balance_enabled_wave = 7
        self.bot_center_lane_penalty = 135
        self.bot_flank_override_ratio = 0.78
        self.bot_flank_critical_depth_ratio = 0.72
        self.bot_flank_critical_margin_px = 24
        self.bot_frontline_any_lane_depth_ratio = 0.62
        self.bot_frontline_priority_enabled_wave = 7
        self.bot_frontline_row_bonus = 240
        self.bot_frontline_lane_override_margin_px = 24
        self.bot_frontline_lane_override_depth_ratio = 0.55
        self.bot_late_game_wave = 27
        self.bot_late_chase_distance_px = 110
        self.bot_late_target_lock_ms = 170
        self.bot_late_territory_ratio = 0.64
        self.bot_late_frontline_lane_margin = 145
        self.bot_late_fire_lane_bonus = 10
        self.wave27_support_applied = False

        # One-time progression aid for difficult later waves.
        self.level8_assets_boost_applied = False

        # Autoplay automation and analytics.
        self.autoplay_mode = False
        self.autoplay_restart_on_powerup_depleted = True
        self.autoplay_restart_delay_ms = 1200
        self.autoplay_powerup_depleted_grace_ms = 4500
        self.autoplay_restart_pending_at = 0
        self.run_started_at = 0
        self.run_had_powerup_activity = False
        self.last_powerup_activity_at = 0
        self.current_run_recorded = False

        self._history_json_path = Path(__file__).resolve().parent / "autoplay_history.json"
        self._history_md_path = Path(__file__).resolve().parent / "autoplay_history.md"
        self.autoplay_history = self._load_autoplay_history()

        # Timed power-up state.
        self.rapid_fire_until = 0
        self.shield_until = 0

        # Combo state.
        self.combo_timeout_ms = 2200
        self.combo_expires_at = 0

        # Floating text feedback.
        self.popup_font = pygame.font.SysFont(None, 44)
        self.popup_text_image = None
        self.popup_rect = None
        self.popup_expires_at = 0

        # Wave metadata.
        self.wave_style = "normal"
        self.last_fleet_edge_event_at = 0

        self._create_fleet()

    def run_game(self):
        """Start the main loop for the game."""
        while True:
            self._check_events()

            if self.game_active:
                if self.bot_enabled:
                    self._run_autopilot()

                self.ship.update()
                self._update_bullets()
                self._update_aliens()
                self._update_powerups()
                self._update_effect_timers()

                if self.autoplay_mode:
                    self._check_autoplay_powerup_reset()

                if self.space_pressed:
                    self._fire_bullet()
            elif self.autoplay_mode:
                self._maybe_restart_after_run_end()

            self._update_screen()
            self.clock.tick(60)

    def _check_events(self):
        """Respond to keypresses and mouse events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                self._check_keydown_events(event)
            elif event.type == pygame.KEYUP:
                self._check_keyup_events(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                self._check_play_button(mouse_pos)

    def _check_play_button(self, mouse_pos):
        """Start a new game when the player clicks Play."""
        button_clicked = self.play_button.rect.collidepoint(mouse_pos)
        if button_clicked and not self.game_active:
            self.start_new_game()

    def _check_keydown_events(self, event):
        """Respond to keypresses."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = True
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = True
        elif event.key == pygame.K_q:
            sys.exit()
        elif event.key == pygame.K_SPACE:
            self.space_pressed = True
            self._fire_bullet()
        elif event.key == pygame.K_b:
            self.bot_enabled = not self.bot_enabled
            bot_state = "Bot ON" if self.bot_enabled else "Bot OFF"
            self._show_popup(bot_state, (20, 110, 60))

    def _check_keyup_events(self, event):
        """Respond to key releases."""
        if event.key == pygame.K_RIGHT:
            self.ship.moving_right = False
        elif event.key == pygame.K_LEFT:
            self.ship.moving_left = False
        elif event.key == pygame.K_SPACE:
            self.space_pressed = False

    def start_new_game(self):
        """Reset and start a fresh game session."""
        self.settings.initialize_dynamic_settings()
        self.stats.reset_stats()

        self.bullets.empty()
        self.aliens.empty()
        self.powerups.empty()

        self.rapid_fire_until = 0
        self.shield_until = 0
        self.combo_expires_at = 0
        self.last_shot_time = 0
        self.space_pressed = False
        self.ship.moving_left = False
        self.ship.moving_right = False
        self.bot_locked_target = None
        self.bot_target_lock_until = 0
        self.level8_assets_boost_applied = False
        self.wave27_support_applied = False
        self.autoplay_restart_pending_at = 0
        self.run_started_at = pygame.time.get_ticks()
        self.run_had_powerup_activity = False
        self.last_powerup_activity_at = self.run_started_at
        self.current_run_recorded = False

        self._create_fleet()
        self.ship.center_ship()

        self.sb.prep_score()
        self.sb.prep_high_score()
        self.sb.prep_level()
        self.sb.prep_wave()
        self.sb.prep_combo()
        self.sb.prep_powerup_status()
        self.sb.prep_ships()

        self.game_active = True
        pygame.mouse.set_visible(False)

    def _run_autopilot(self):
        """Move and shoot automatically based on threats and opportunities."""
        if not self.aliens and not self.powerups:
            self.ship.moving_left = False
            self.ship.moving_right = False
            self.bot_locked_target = None
            return

        runtime = self._get_bot_runtime_profile()
        ship_center = self.ship.rect.centerx
        target_x = ship_center
        mode = self._get_bot_mode(ship_center)
        priority_lane_x, priority_lane_index = None, None
        if self.stats.wave >= self.bot_lane_balance_enabled_wave:
            priority_lane_x, priority_lane_index = self._get_priority_lane(ship_center)
        attack_target, attack_target_x = self._choose_attack_target(
            ship_center,
            mode,
            priority_lane_x,
            priority_lane_index,
        )
        powerup_target = self._choose_powerup_target(ship_center)
        danger_ratio = self._get_bot_danger_ratio()
        attack_priority = (
            mode != "farm"
            or len(self.aliens) >= self.bot_attack_priority_alien_count
            or runtime["force_attack_priority"]
            or priority_lane_x is not None
        )

        # Chase power-ups opportunistically, but avoid long unsafe detours.
        if powerup_target and not attack_priority:
            powerup_dx = abs(powerup_target.rect.centerx - ship_center)
            powerup_lane_safe = not self._is_lane_dangerous(
                powerup_target.rect.centerx,
                self.bot_powerup_lane_margin,
                self.bot_powerup_danger_cutoff,
            )

            if powerup_lane_safe or (powerup_dx <= runtime["chase_distance_px"] and danger_ratio < 0.82):
                target_x = powerup_target.rect.centerx
        elif attack_target:
            target_x = attack_target_x

        # Reposition if a low alien is directly threatening the ship's lane.
        imminent_danger = self._is_lane_dangerous(
            ship_center,
            self.bot_ship_lane_margin,
            self.bot_ship_danger_cutoff,
        )
        imminent_danger = imminent_danger or mode in ("defend", "evade")
        if imminent_danger:
            if mode == "evade":
                target_x = self._find_safest_x(ship_center)
            elif attack_target:
                target_x = attack_target_x
            else:
                target_x = self._find_safest_x(ship_center)

        if mode in ("defend", "evade") and priority_lane_x is not None:
            target_x = priority_lane_x

        dx = target_x - ship_center
        dead_zone = 14
        self.ship.moving_left = dx < -dead_zone
        self.ship.moving_right = dx > dead_zone

        # Always allow fallback fire so the bot never gets stuck in move-only mode.
        should_fire = self._bot_should_fire(ship_center, attack_target, attack_target_x, mode)
        if not should_fire and self.aliens and len(self.bullets) == 0:
            should_fire = True

        if should_fire:
            self._fire_bullet()

    def _bot_should_fire(self, ship_center, attack_target, attack_target_x, mode):
        """Return True when the bot has a good chance to land a hit."""
        if not attack_target:
            return False

        runtime = self._get_bot_runtime_profile()

        # Widen lane thresholds as waves rise to keep damage output high.
        wave_bonus = min((self.stats.wave - 1) * 2, 10)
        if self.is_rapid_fire_active():
            lane_threshold = self.bot_rapid_fire_lane_threshold
        else:
            lane_threshold = self.bot_base_fire_lane_threshold + wave_bonus
        lane_threshold += runtime["fire_lane_bonus"]

        target_x = attack_target_x
        if mode == "defend":
            lane_threshold += 6
        elif mode == "evade":
            lane_threshold -= 8

        if abs(target_x - ship_center) <= lane_threshold:
            return True

        # Fallback: if any alien is in a close firing lane above the ship, fire.
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= self.ship.rect.top:
                continue
            if abs(self._predict_alien_center_x(alien) - ship_center) <= 46:
                return True

        return False

    def _predict_alien_center_x(self, alien):
        """Predict where an alien will be when a bullet reaches its height."""
        bullet_speed = max(self.settings.bullet_speed, 0.1)
        vertical_distance = max(self.ship.rect.top - alien.rect.bottom, 0)
        travel_frames = vertical_distance / bullet_speed

        return self._predict_alien_center_x_at_frames(alien, travel_frames)

    def _predict_alien_center_x_at_frames(self, alien, frames):
        """Predict alien center x after a number of frames."""
        frames = max(0.0, min(frames, 180.0))

        vx = self._estimate_alien_horizontal_speed(alien)
        predicted_x = alien.rect.centerx + vx * frames * self.bot_lead_factor

        half_width = alien.rect.width // 2
        min_x = half_width
        max_x = self.settings.screen_width - half_width
        return max(min_x, min(int(predicted_x), max_x))

    def _estimate_alien_horizontal_speed(self, alien):
        """Estimate horizontal speed in pixels/frame for targeting lead."""
        base_speed = self.settings.alien_speed * alien.speed_multiplier

        if alien.alien_type == "boss":
            return base_speed * alien.boss_direction

        if self.wave_style == "boss" and alien.alien_type != "boss":
            return base_speed * alien.local_direction

        if alien.alien_type == "zigzag":
            # Combine drift with local zigzag oscillation velocity estimate.
            drift = base_speed * self.settings.fleet_direction
            phase = pygame.time.get_ticks() / 180.0 + alien.zigzag_phase
            zigzag_speed = (alien.zigzag_amplitude / 10.8) * math.cos(phase)
            return drift + zigzag_speed

        return base_speed * self.settings.fleet_direction

    def _choose_powerup_target(self, ship_center):
        """Choose a power-up target with urgency and usefulness in mind."""
        if not self.powerups:
            return None

        preferred_type = None
        danger_ratio = self._get_bot_danger_ratio()
        if not self.is_shield_active() and danger_ratio >= self.bot_shield_danger_threshold:
            preferred_type = "shield"
        elif not self.is_rapid_fire_active():
            preferred_type = "rapid_fire"

        candidates = self.powerups.sprites()
        if preferred_type:
            preferred = [p for p in candidates if p.power_type == preferred_type]
            if preferred:
                candidates = preferred

        return max(
            candidates,
            key=lambda powerup: (
                powerup.rect.y * 1.2
                - abs(powerup.rect.centerx - ship_center)
                + (50 if powerup.power_type == "rapid_fire" else 0)
            )
        )

    def _choose_attack_target(self, ship_center, mode, priority_lane_x=None, priority_lane_index=None):
        """Pick a target alien weighted by danger and alignment."""
        if not self.aliens:
            self.bot_locked_target = None
            return None, ship_center

        runtime = self._get_bot_runtime_profile()
        now = pygame.time.get_ticks()
        if self.bot_locked_target and self.bot_locked_target.alive() and now < self.bot_target_lock_until:
            locked_x = self._predict_alien_center_x(self.bot_locked_target)
            if (
                mode in ("defend", "evade")
                and priority_lane_x is not None
                and abs(locked_x - priority_lane_x) > self.bot_lane_switch_threshold
            ):
                self.bot_target_lock_until = 0
            else:
                return self.bot_locked_target, locked_x

        profile = self._get_wave_attack_profile()
        best_alien = None
        best_x = ship_center
        best_score = float("-inf")

        for alien in self.aliens.sprites():
            aim_x, score = self._score_attack_candidate(
                alien,
                ship_center,
                profile,
                mode,
                priority_lane_x,
                priority_lane_index,
            )
            if score > best_score:
                best_alien = alien
                best_x = aim_x
                best_score = score

        self.bot_locked_target = best_alien
        self.bot_target_lock_until = now + runtime["target_lock_ms"]
        return best_alien, best_x

    def _score_attack_candidate(
        self,
        alien,
        ship_center,
        profile,
        mode,
        priority_lane_x=None,
        priority_lane_index=None,
    ):
        """Score candidate aliens using interception and invasion urgency."""
        bullet_speed = max(self.settings.bullet_speed, 0.1)
        vertical_distance = max(self.ship.rect.top - alien.rect.bottom, 0)
        travel_frames = vertical_distance / bullet_speed
        aim_x = self._predict_alien_center_x_at_frames(alien, travel_frames)

        lane_distance = abs(aim_x - ship_center)
        threat_score = self._get_alien_threat_score(alien, ship_center, profile)
        eta_frames = self._estimate_time_to_territory_frames(alien)
        eta_urgency = max(0.0, self.bot_eta_critical_frames - eta_frames) * 1.9

        alignment_penalty = lane_distance * (1.08 if mode == "farm" else 0.9)
        health_penalty = alien.health * 8.0

        # Keep wave 6 and below on the legacy target-scoring behavior.
        if self.stats.wave < self.bot_frontline_priority_enabled_wave:
            if mode == "evade":
                eta_urgency *= 0.6
                alignment_penalty *= 1.2

            score = threat_score + eta_urgency - alignment_penalty - health_penalty
        else:
            # Prioritize aliens in the front-most row so encroaching enemies are
            # handled before targets deeper in the formation.
            front_row_bonus = 0.0
            if self.aliens:
                front_bottom = max(a.rect.bottom for a in self.aliens.sprites())
                front_band_px = max(18, alien.rect.height)
                if alien.rect.bottom >= front_bottom - front_band_px:
                    depth_ratio = min(alien.rect.bottom / self.settings.screen_height, 1.0)
                    front_row_bonus = self.bot_frontline_row_bonus + depth_ratio * 95.0

            if mode == "evade":
                eta_urgency *= 0.6
                alignment_penalty *= 1.2
            elif mode == "defend":
                alignment_penalty *= 0.82

            score = threat_score + eta_urgency + front_row_bonus - alignment_penalty - health_penalty

        if priority_lane_x is not None:
            lane_bias = max(0.0, 170.0 - abs(aim_x - priority_lane_x))
            score += lane_bias * 0.9

        if priority_lane_index is not None and self._get_lane_index(aim_x) == priority_lane_index:
            score += self.bot_lane_priority_bonus

        return aim_x, score

    def _get_priority_lane(self, ship_center):
        """Return lane center/index that needs immediate frontline attention."""
        lane_centers = self._get_lane_centers()

        frontline_override = None
        if self.stats.wave >= self.bot_frontline_priority_enabled_wave:
            frontline_override = self._get_frontline_lane_override(lane_centers)
        if frontline_override is not None:
            return lane_centers[frontline_override], frontline_override

        lane_scores = self._compute_lane_pressures(lane_centers)

        if not lane_scores or max(lane_scores) < self.bot_lane_priority_min_score:
            return None, None

        critical_flank_idx = self._get_critical_flank_lane()
        if critical_flank_idx is not None:
            return lane_centers[critical_flank_idx], critical_flank_idx

        left_score, _, right_score = lane_scores
        dual_flank = (
            left_score >= self.bot_lane_dual_flank_threshold
            and right_score >= self.bot_lane_dual_flank_threshold
        )

        adjusted_scores = lane_scores.copy()
        adjusted_scores[1] = max(0.0, adjusted_scores[1] - self.bot_center_lane_penalty)

        best_flank_idx = 0 if adjusted_scores[0] >= adjusted_scores[2] else 2
        best_flank_score = adjusted_scores[best_flank_idx]
        center_score = adjusted_scores[1]

        if dual_flank and abs(left_score - right_score) <= 45:
            # Break symmetry by covering the side farther from current ship lane.
            left_distance = abs(lane_centers[0] - ship_center)
            right_distance = abs(lane_centers[2] - ship_center)
            lane_index = 0 if left_distance > right_distance else 2
        elif (
            best_flank_score >= self.bot_lane_priority_min_score
            and best_flank_score >= center_score * self.bot_flank_override_ratio
        ):
            lane_index = best_flank_idx
        else:
            lane_index = max(range(len(adjusted_scores)), key=lambda idx: adjusted_scores[idx])

        return lane_centers[lane_index], lane_index

    def _get_critical_flank_lane(self):
        """Return flank lane index when a side has immediate invasion risk."""
        critical_y = self.settings.screen_height * self.bot_flank_critical_depth_ratio
        left_boundary = self.settings.screen_width * 0.34
        right_boundary = self.settings.screen_width * 0.66

        left_max_bottom = 0
        center_max_bottom = 0
        right_max_bottom = 0

        for alien in self.aliens.sprites():
            if alien.rect.centerx <= left_boundary:
                left_max_bottom = max(left_max_bottom, alien.rect.bottom)
            elif alien.rect.centerx >= right_boundary:
                right_max_bottom = max(right_max_bottom, alien.rect.bottom)
            else:
                center_max_bottom = max(center_max_bottom, alien.rect.bottom)

        left_critical = left_max_bottom >= critical_y
        right_critical = right_max_bottom >= critical_y

        if left_critical and not right_critical and left_max_bottom >= center_max_bottom - self.bot_flank_critical_margin_px:
            return 0
        if right_critical and not left_critical and right_max_bottom >= center_max_bottom - self.bot_flank_critical_margin_px:
            return 2

        if left_critical and right_critical:
            if left_max_bottom >= right_max_bottom + self.bot_flank_critical_margin_px:
                return 0
            if right_max_bottom >= left_max_bottom + self.bot_flank_critical_margin_px:
                return 2

        return None

    def _compute_lane_pressures(self, lane_centers):
        """Compute pressure score for each lane based on deep frontline enemies."""
        scores = [0.0 for _ in lane_centers]
        depth_ratio = self.bot_lane_pressure_depth_ratio
        if self.stats.wave >= self.bot_frontline_priority_enabled_wave:
            depth_ratio = max(0.5, depth_ratio - 0.05)
        depth_cutoff = self.settings.screen_height * depth_ratio

        for alien in self.aliens.sprites():
            if alien.rect.bottom < depth_cutoff:
                continue

            depth_factor = 1.0 + (alien.rect.bottom - depth_cutoff) / self.settings.screen_height
            nearest_idx = min(
                range(len(lane_centers)),
                key=lambda idx: abs(alien.rect.centerx - lane_centers[idx]),
            )
            nearest_distance = abs(alien.rect.centerx - lane_centers[nearest_idx])
            primary_pressure = max(0.0, 170.0 - nearest_distance) * depth_factor
            scores[nearest_idx] += primary_pressure

            # Add a small bleed to neighboring lanes only to avoid abrupt oscillation.
            for neighbor_idx in (nearest_idx - 1, nearest_idx + 1):
                if 0 <= neighbor_idx < len(lane_centers):
                    neighbor_distance = abs(alien.rect.centerx - lane_centers[neighbor_idx])
                    bleed_pressure = max(0.0, 70.0 - neighbor_distance) * depth_factor * 0.35
                    scores[neighbor_idx] += bleed_pressure

        return scores

    def _get_frontline_lane_override(self, lane_centers):
        """Return lane index if one lane's frontline clearly leads the invasion."""
        lane_max_bottoms = [0 for _ in lane_centers]

        for alien in self.aliens.sprites():
            lane_idx = min(
                range(len(lane_centers)),
                key=lambda idx: abs(alien.rect.centerx - lane_centers[idx]),
            )
            lane_max_bottoms[lane_idx] = max(lane_max_bottoms[lane_idx], alien.rect.bottom)

        if max(lane_max_bottoms) == 0:
            return None

        lead_idx = max(range(len(lane_max_bottoms)), key=lambda idx: lane_max_bottoms[idx])
        lead_bottom = lane_max_bottoms[lead_idx]
        depth_cutoff = self.settings.screen_height * self.bot_frontline_lane_override_depth_ratio

        if lead_bottom < depth_cutoff:
            return None

        second_bottom = max(
            lane_max_bottoms[idx]
            for idx in range(len(lane_max_bottoms))
            if idx != lead_idx
        )
        if lead_bottom - second_bottom < self.bot_frontline_lane_override_margin_px:
            return None

        return lead_idx

    def _get_lane_centers(self):
        """Return three strategic lane centers used by frontline balancing."""
        return [
            int(self.settings.screen_width * 0.23),
            int(self.settings.screen_width * 0.50),
            int(self.settings.screen_width * 0.77),
        ]

    def _get_lane_index(self, x_position):
        """Map x position to nearest strategic lane index."""
        lane_centers = self._get_lane_centers()
        return min(range(len(lane_centers)), key=lambda idx: abs(lane_centers[idx] - x_position))

    def _estimate_time_to_territory_frames(self, alien):
        """Estimate frames before alien reaches the defensive territory line."""
        runtime = self._get_bot_runtime_profile()
        frontline_y = self.settings.screen_height * runtime["territory_ratio"]
        if alien.rect.bottom >= frontline_y:
            return 0.0

        y_distance = frontline_y - alien.rect.bottom
        # Approximate descent rate from periodic fleet drops.
        drop_per_step = self.settings.fleet_drop_speed
        horizontal_speed = max(abs(self._estimate_alien_horizontal_speed(alien)), 0.2)
        step_frames = max(self.settings.screen_width / horizontal_speed, 1.0)
        descent_rate = drop_per_step / step_frames

        if descent_rate <= 0:
            return 9999.0

        return y_distance / descent_rate

    def _get_bot_mode(self, ship_center):
        """Select tactical mode: farm, defend, or evade."""
        danger_ratio = self._get_bot_danger_ratio()
        frontline_threat = self._has_frontline_threat(ship_center)

        if danger_ratio >= self.bot_evade_danger_threshold and frontline_threat:
            return "evade"
        if frontline_threat or danger_ratio >= self.bot_defend_danger_threshold:
            return "defend"
        return "farm"

    def _is_lane_dangerous(self, lane_x, margin, min_bottom_ratio):
        """Return True when a lane has a low alien close to the ship zone."""
        wave_tighten = min((self.stats.wave - 1) * 0.03, 0.12)
        adjusted_ratio = max(min_bottom_ratio - wave_tighten, 0.60)
        adjusted_margin = max(margin - min((self.stats.wave - 1) * 1.6, 12), 70)
        cutoff = self.settings.screen_height * adjusted_ratio

        for alien in self.aliens.sprites():
            if alien.rect.bottom >= cutoff and abs(alien.rect.centerx - lane_x) <= adjusted_margin:
                return True
        return False

    def _has_frontline_threat(self, ship_center):
        """Return True when aliens are entering the player's defensive territory."""
        runtime = self._get_bot_runtime_profile()
        frontline_y = self.settings.screen_height * runtime["territory_ratio"]
        any_lane_depth_y = self.settings.screen_height * self.bot_frontline_any_lane_depth_ratio
        frontline_lane_margin = runtime["frontline_lane_margin"]
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= frontline_y:
                return True
            if alien.rect.bottom >= any_lane_depth_y:
                return True
            if (
                alien.rect.bottom >= self.settings.screen_height * 0.62
                and abs(alien.rect.centerx - ship_center) <= frontline_lane_margin
            ):
                return True
        return False

    def _get_wave_attack_profile(self):
        """Return target-weight profile that reflects each wave strategy."""
        profile = {
            "depth_weight": 300.0,
            "lane_weight": 1.2,
            "frontline_bonus": 230.0,
            "health_penalty": 8.0,
            "proximity_bonus": 140.0,
        }

        if self.wave_style == "swift":
            profile["depth_weight"] = 330.0
            profile["lane_weight"] = 1.45
            profile["frontline_bonus"] = 260.0
            profile["health_penalty"] = 6.0
        elif self.wave_style == "tank":
            profile["depth_weight"] = 335.0
            profile["lane_weight"] = 1.3
            profile["frontline_bonus"] = 280.0
            profile["health_penalty"] = 4.0
        elif self.wave_style == "zigzag":
            profile["depth_weight"] = 325.0
            profile["lane_weight"] = 1.65
            profile["frontline_bonus"] = 250.0
            profile["health_penalty"] = 7.0
        elif self.wave_style == "boss":
            profile["depth_weight"] = 345.0
            profile["lane_weight"] = 1.8
            profile["frontline_bonus"] = 300.0
            profile["health_penalty"] = 5.0

        return profile

    def _get_alien_threat_score(self, alien, ship_center, profile):
        """Score alien urgency with strong emphasis on invasion prevention."""
        runtime = self._get_bot_runtime_profile()
        screen_h = self.settings.screen_height
        depth_ratio = min(alien.rect.bottom / screen_h, 1.0)
        frontline_y = screen_h * runtime["territory_ratio"]

        predicted_x = self._predict_alien_center_x(alien)
        lane_distance = abs(predicted_x - ship_center)
        lane_score = max(0.0, 240.0 - lane_distance) * profile["lane_weight"]

        score = depth_ratio * profile["depth_weight"] + lane_score

        if alien.rect.bottom >= frontline_y:
            score += profile["frontline_bonus"] + (alien.rect.bottom - frontline_y) * 2.2

        if lane_distance <= runtime["frontline_lane_margin"] and alien.rect.bottom >= screen_h * 0.62:
            score += profile["proximity_bonus"]

        score -= alien.health * profile["health_penalty"]
        return score

    def _get_bot_danger_ratio(self):
        """Estimate current threat level from density and alien depth."""
        if not self.aliens:
            return 0.0

        alien_count = len(self.aliens)
        avg_depth = sum(alien.rect.bottom for alien in self.aliens) / alien_count
        density_score = min(alien_count / 24.0, 1.0)
        depth_score = min(avg_depth / self.settings.screen_height, 1.0)
        return density_score * 0.45 + depth_score * 0.55

    def _get_bot_runtime_profile(self):
        """Return runtime bot parameters, including late-game adaptations."""
        if self.stats.wave >= self.bot_late_game_wave:
            return {
                "chase_distance_px": self.bot_late_chase_distance_px,
                "target_lock_ms": self.bot_late_target_lock_ms,
                "territory_ratio": self.bot_late_territory_ratio,
                "frontline_lane_margin": self.bot_late_frontline_lane_margin,
                "fire_lane_bonus": self.bot_late_fire_lane_bonus,
                "force_attack_priority": True,
            }

        return {
            "chase_distance_px": self.bot_chase_distance_px,
            "target_lock_ms": self.bot_target_lock_ms,
            "territory_ratio": self.bot_territory_ratio,
            "frontline_lane_margin": self.bot_frontline_lane_margin,
            "fire_lane_bonus": 0,
            "force_attack_priority": False,
        }

    def _find_safest_x(self, ship_center):
        """Find a safer lane by sampling candidate x positions."""
        left_bound = self.ship.rect.width // 2 + 10
        right_bound = self.settings.screen_width - self.ship.rect.width // 2 - 10
        candidate_positions = [
            left_bound,
            int(self.settings.screen_width * 0.25),
            int(self.settings.screen_width * 0.50),
            int(self.settings.screen_width * 0.75),
            right_bound,
        ]

        def lane_risk(x_pos):
            risk = 0
            for alien in self.aliens.sprites():
                if alien.rect.bottom >= self.settings.screen_height * 0.58:
                    distance = abs(alien.rect.centerx - x_pos)
                    if distance < 85:
                        risk += 100 - distance
                    elif distance < 150:
                        risk += 20
            # Prefer shorter moves when lanes are similarly safe.
            risk += abs(x_pos - ship_center) * 0.08
            return risk

        return min(candidate_positions, key=lane_risk)

    def _fire_bullet(self):
        """Create a new bullet and add it to the bullets group."""
        now = pygame.time.get_ticks()
        fire_interval = self.settings.normal_fire_interval_ms
        if self.is_rapid_fire_active():
            fire_interval = self.settings.rapid_fire_interval_ms

        if now - self.last_shot_time < fire_interval:
            return

        if len(self.bullets) < self.settings.bullets_allowed:
            new_bullet = Bullet(self)
            self.bullets.add(new_bullet)
            self.last_shot_time = now

    def _update_bullets(self):
        """Update position of bullets and get rid of old bullets."""
        # Update bullet positions.
        self.bullets.update()

        # Get rid of bullets that have disappeared.
        for bullet in self.bullets.copy():
            if bullet.rect.bottom <= 0:
                self.bullets.remove(bullet)

        self._check_bullet_alien_collisions()

    def _check_bullet_alien_collisions(self):
        """Respond to bullet-alien collisions."""
        collisions = pygame.sprite.groupcollide(
            self.bullets, self.aliens, True, False)

        total_points = 0
        if collisions:
            for hit_aliens in collisions.values():
                for alien in hit_aliens:
                    # Group collisions can include the same alien more than once.
                    if not alien.alive():
                        continue

                    if alien.take_damage():
                        awarded_points = self._register_alien_kill(alien.points)
                        total_points += awarded_points
                        self._maybe_spawn_powerup(alien.rect.center)
                        alien.kill()

            if total_points:
                self._show_popup(f"+{total_points}", (35, 90, 30))
                self.sb.prep_score()
                self.sb.prep_combo()
                self.sb.check_high_score()

        if not self.aliens:
            self._start_next_wave()

    def _register_alien_kill(self, base_points):
        """Apply combo multiplier and return awarded points for a kill."""
        now = pygame.time.get_ticks()
        if now <= self.combo_expires_at:
            self.stats.combo_count += 1
        else:
            self.stats.combo_count = 1

        self.combo_expires_at = now + self.combo_timeout_ms
        self.stats.combo_multiplier = min(1 + (self.stats.combo_count - 1) // 3, 5)

        awarded = base_points * self.stats.combo_multiplier
        self.stats.score += awarded
        return awarded

    def _start_next_wave(self):
        """Advance progression and create the next wave."""
        self.bullets.empty()
        self.powerups.empty()
        self.settings.increase_speed()

        self.stats.wave += 1
        self.stats.level = self.stats.wave

        if self.stats.wave >= 8 and not self.level8_assets_boost_applied:
            self.stats.ships_left *= 2
            self.level8_assets_boost_applied = True
            self.sb.prep_ships()
            self._show_popup("Jet Assets Doubled!", (20, 105, 40))

        if self.stats.wave >= self.bot_late_game_wave and not self.wave27_support_applied:
            self.stats.ships_left += 2
            self.wave27_support_applied = True
            self.sb.prep_ships()

            now = pygame.time.get_ticks()
            self.shield_until = max(self.shield_until, now) + self.settings.shield_duration_ms
            self.rapid_fire_until = max(self.rapid_fire_until, now) + self.settings.rapid_fire_duration_ms
            self._show_popup("Late-Game Protocol Active", (180, 70, 30))

        self._create_fleet()
        self._show_popup(f"Wave {self.stats.wave}", (40, 60, 120))

        self.sb.prep_level()
        self.sb.prep_wave()
        self.sb.prep_combo()

    def _maybe_spawn_powerup(self, center):
        """Randomly drop a power-up where an alien was destroyed."""
        if random.random() > self.settings.powerup_drop_chance:
            return

        power_type = random.choice(["rapid_fire", "shield"])
        self.powerups.add(PowerUp(self, center, power_type))
        self.run_had_powerup_activity = True
        self.last_powerup_activity_at = pygame.time.get_ticks()

    def _ship_hit(self):
        """Respond to the ship being hit by an alien."""
        if self.is_shield_active():
            self.shield_until = 0
            self.sb.prep_powerup_status()
            self._show_popup("Shield Blocked!", (60, 110, 190))
            return

        if self.stats.ships_left > 0:
            # Decrement ships_left.
            self.stats.ships_left -= 1
            self.sb.prep_ships()

            self.stats.combo_count = 0
            self.stats.combo_multiplier = 1
            self.combo_expires_at = 0
            self.sb.prep_combo()

            # Get rid of any remaining bullets and aliens.
            self.bullets.empty()
            self.aliens.empty()
            self.powerups.empty()

            # Create a new fleet and center the ship.
            self._create_fleet()
            self.ship.center_ship()

            # Pause.
            sleep(0.5)
        else:
            self._end_current_run("ships_depleted")

    def _update_aliens(self):
        """Update the positions of all aliens in the fleet."""
        """Check if the fleet is at an edge, then update positions."""
        if self.wave_style != "boss":
            self._check_fleet_edges()
        self.aliens.update()

        # Look for alien-ship collisions.
        if pygame.sprite.spritecollideany(self.ship, self.aliens):
            self._ship_hit()

        # Look for aliens hitting the bottom of the screen.
        self._check_aliens_bottom()

    def _check_aliens_bottom(self):
        """Check if any aliens have reached the bottom of the screen."""
        for alien in self.aliens.sprites():
            if alien.rect.bottom >= self.settings.screen_height:
                # Treat this the same as if the ship got hit.
                self._ship_hit()
                break

    def _update_powerups(self):
        """Move power-ups and apply them when collected by the ship."""
        self.powerups.update()

        for powerup in self.powerups.copy():
            if powerup.rect.top > self.settings.screen_height:
                self.powerups.remove(powerup)

        collected = pygame.sprite.spritecollide(self.ship, self.powerups, True)
        for powerup in collected:
            self._apply_powerup(powerup.power_type)

    def _apply_powerup(self, power_type):
        """Apply a picked power-up effect to the player."""
        now = pygame.time.get_ticks()
        self.run_had_powerup_activity = True
        self.last_powerup_activity_at = now

        if power_type == "rapid_fire":
            self.rapid_fire_until = max(self.rapid_fire_until, now) + \
                self.settings.rapid_fire_duration_ms
            self._show_popup("Rapid Fire!", (190, 50, 50))
        elif power_type == "shield":
            self.shield_until = max(self.shield_until, now) + \
                self.settings.shield_duration_ms
            self._show_popup("Shield Up!", (50, 90, 180))

        self.sb.prep_powerup_status()

    def _update_effect_timers(self):
        """Handle combo timeout and power-up expiration updates."""
        now = pygame.time.get_ticks()

        if self.stats.combo_count > 0 and now > self.combo_expires_at:
            self.stats.combo_count = 0
            self.stats.combo_multiplier = 1
            self.sb.prep_combo()

        self.sb.prep_powerup_status()

    def _check_autoplay_powerup_reset(self):
        """Auto-restart autoplay when power-up resources have fully dried up."""
        if not self.autoplay_restart_on_powerup_depleted:
            return

        now = pygame.time.get_ticks()
        if self.is_rapid_fire_active() or self.is_shield_active() or self.powerups:
            self.run_had_powerup_activity = True
            self.last_powerup_activity_at = now
            return

        if not self.run_had_powerup_activity:
            return

        if now - self.last_powerup_activity_at >= self.autoplay_powerup_depleted_grace_ms:
            self._end_current_run("powerups_depleted")

    def _maybe_restart_after_run_end(self):
        """Restart autoplay shortly after a run finishes."""
        if not self.autoplay_restart_pending_at:
            return

        now = pygame.time.get_ticks()
        if now - self.autoplay_restart_pending_at >= self.autoplay_restart_delay_ms:
            self.start_new_game()
            self._show_popup("Autoplay Restarted", (30, 90, 40))

    def _end_current_run(self, reason):
        """Finalize run state, persist analytics, and schedule autoplay restart."""
        self._record_run(reason)
        self.game_active = False
        if not self.autoplay_mode:
            pygame.mouse.set_visible(True)
        self.autoplay_restart_pending_at = pygame.time.get_ticks()

    def _record_run(self, reason):
        """Persist one completed run for later ranking and review."""
        if self.current_run_recorded:
            return

        now = pygame.time.get_ticks()
        duration_ms = max(0, now - self.run_started_at)
        record = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "reason": reason,
            "level": int(self.stats.level),
            "wave": int(self.stats.wave),
            "score": int(self.stats.score),
            "ships_left": int(self.stats.ships_left),
            "duration_seconds": round(duration_ms / 1000.0, 1),
        }

        self.autoplay_history.append(record)
        self.autoplay_history.sort(
            key=lambda run: (run.get("level", 0), run.get("score", 0)),
            reverse=True,
        )

        self._save_autoplay_history()
        self._write_autoplay_history_markdown()
        self.current_run_recorded = True

    def _load_autoplay_history(self):
        """Load prior autoplay run history from disk."""
        if not self._history_json_path.exists():
            return []

        try:
            with self._history_json_path.open("r", encoding="utf-8") as history_file:
                data = json.load(history_file)
            if isinstance(data, list):
                return data
            return []
        except (OSError, json.JSONDecodeError):
            return []

    def _save_autoplay_history(self):
        """Save autoplay run history to json."""
        try:
            with self._history_json_path.open("w", encoding="utf-8") as history_file:
                json.dump(self.autoplay_history, history_file, indent=2)
        except OSError:
            pass

    def _write_autoplay_history_markdown(self):
        """Write a human-readable leaderboard sorted by level then score."""
        lines = [
            "# Autoplay Run History",
            "",
            "Sorted by highest level first, then highest score.",
            "",
            "| Rank | Level | Score | Wave | Ships Left | Duration (s) | Reason | Timestamp |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]

        for index, run in enumerate(self.autoplay_history, start=1):
            lines.append(
                "| "
                f"{index} | {run.get('level', 0)} | {run.get('score', 0)} | "
                f"{run.get('wave', 0)} | {run.get('ships_left', 0)} | "
                f"{run.get('duration_seconds', 0)} | {run.get('reason', '')} | "
                f"{run.get('timestamp', '')} |"
            )

        try:
            self._history_md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            pass

    def _create_fleet(self):
        """Create the fleet of aliens."""
        self.aliens.empty()

        if self.stats.wave % self.settings.boss_wave_interval == 0:
            self.wave_style = "boss"
            boss = Alien(self, "boss")
            boss.rect.midtop = (self.screen.get_rect().centerx, 70)
            boss.x = float(boss.rect.x)
            self.aliens.add(boss)

            left_guard = Alien(self, "swift")
            left_guard.rect.x = boss.rect.left - left_guard.rect.width - 20
            left_guard.rect.y = boss.rect.y + 30
            left_guard.x = float(left_guard.rect.x)
            left_guard.local_direction = 1
            self.aliens.add(left_guard)

            right_guard = Alien(self, "swift")
            right_guard.rect.x = boss.rect.right + 20
            right_guard.rect.y = boss.rect.y + 30
            right_guard.x = float(right_guard.rect.x)
            right_guard.local_direction = -1
            self.aliens.add(right_guard)
            return

        wave_cycle = ["normal", "swift", "tank", "zigzag"]
        self.wave_style = wave_cycle[(self.stats.wave - 1) % len(wave_cycle)]

        # Create an alien and keep adding aliens until there's no room left.
        # Spacing between aliens is one alien width and one alien height.
        alien = Alien(self, self.wave_style)
        alien_width, alien_height = alien.rect.size

        if self.wave_style == "swift":
            x_spacing = int(alien_width * 1.5)
            y_spacing = int(alien_height * 1.8)
        elif self.wave_style == "tank":
            x_spacing = int(alien_width * 2.3)
            y_spacing = int(alien_height * 2.4)
        else:
            x_spacing = int(alien_width * 2.0)
            y_spacing = int(alien_height * 2.0)

        current_x, current_y = alien_width, alien_height
        while current_y < (self.settings.screen_height - 3 * alien_height):
            while current_x < (self.settings.screen_width - 2 * alien_width):
                self._create_alien(current_x, current_y)
                current_x += x_spacing

            # Finished a row; reset x value, and increment y value.
            current_x = alien_width
            current_y += y_spacing

    def _create_alien(self, x_position, y_position):
        """Create an alien and place it in the fleet."""
        new_alien = Alien(self, self.wave_style)
        new_alien.x = x_position
        new_alien.rect.x = x_position
        new_alien.rect.y = y_position
        self.aliens.add(new_alien)

    def _check_fleet_edges(self):
        """Respond appropriately if any aliens have reached an edge."""
        now = pygame.time.get_ticks()
        if now - self.last_fleet_edge_event_at < self.settings.fleet_edge_cooldown_ms:
            return

        for alien in self.aliens.sprites():
            if alien.check_edges():
                self._change_fleet_direction()
                self.last_fleet_edge_event_at = now
                break

    def _change_fleet_direction(self):
        """Drop the entire fleet and change the fleet's direction."""
        drop_amount = self.settings.fleet_drop_speed
        if self.wave_style == "zigzag":
            drop_amount = max(3, int(self.settings.fleet_drop_speed * 0.45))

        for alien in self.aliens.sprites():
            alien.rect.y += drop_amount
        self.settings.fleet_direction *= -1

    def _update_screen(self):
        """Up date images on the screen, and flip to the new screen."""
        self.screen.fill(self.settings.bg_color)
        for bullet in self.bullets.sprites():
            bullet.draw_bullet()

        self.ship.blitme()
        self.aliens.draw(self.screen)
        for powerup in self.powerups.sprites():
            powerup.draw()

        self.sb.show_score()

        # Draw temporary floating feedback text.
        if self.popup_text_image and pygame.time.get_ticks() < self.popup_expires_at:
            self.screen.blit(self.popup_text_image, self.popup_rect)

        if not self.game_active:
            self.play_button.draw_button()

        if self.bot_enabled:
            bot_label = self.popup_font.render("BOT", True, (20, 90, 40))
            bot_rect = bot_label.get_rect()
            bot_rect.left = 20
            bot_rect.bottom = self.screen.get_rect().bottom - 20
            self.screen.blit(bot_label, bot_rect)

        pygame.display.flip()

    def _show_popup(self, text, color):
        """Render a short-lived centered message for player feedback."""
        self.popup_text_image = self.popup_font.render(text, True, color)
        self.popup_rect = self.popup_text_image.get_rect()
        self.popup_rect.centerx = self.screen.get_rect().centerx
        self.popup_rect.y = 90
        self.popup_expires_at = pygame.time.get_ticks() + 850

    def is_rapid_fire_active(self):
        """Return True when rapid-fire effect is active."""
        return pygame.time.get_ticks() < getattr(self, "rapid_fire_until", 0)

    def is_shield_active(self):
        """Return True when shield effect is active."""
        return pygame.time.get_ticks() < getattr(self, "shield_until", 0)


if __name__ == '__main__':
    # Make a game instance, and run the game.
    ai = AlienInvasion()
    ai.run_game()