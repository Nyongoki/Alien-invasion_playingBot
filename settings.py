class Settings:
    """A class to store all settings for Alien Invasion."""

    def __init__(self):
        """Initialize the game's settings."""
        # Screen settings
        self.screen_width = 1360
        self.screen_height = 700
        self.bg_color = (230, 230, 230)

        # Ship settings.
        self.ship_limit = 4

        # Bullet settings
        self.bullet_speed = 10.0
        self.bullet_width = 3
        self.bullet_height = 15
        self.bullet_color = (126, 70, 60)
        self.bullets_allowed = 20

        # Fire-rate settings.
        self.normal_fire_interval_ms = 170
        self.rapid_fire_interval_ms = 70

        # Alien settings.
        self.fleet_drop_speed = 10
        self.fleet_edge_cooldown_ms = 280

        # How quickly the game speeds up and scores scale each wave.
        self.speedup_scale = 1.08
        self.score_scale = 1.1

        # Wave and special round settings.
        self.boss_wave_interval = 5

        # Power-up settings.
        self.powerup_drop_chance = 0.12
        self.powerup_fall_speed = 2.2
        self.rapid_fire_duration_ms = 6000
        self.shield_duration_ms = 9000

        # Initialize values that change as the game runs.
        self.initialize_dynamic_settings()

    def initialize_dynamic_settings(self):
        """Initialize settings that change throughout the game."""
        self.ship_speed = 10.0
        self.bullet_speed = 10.0
        self.alien_speed = 3.0

        # fleet_direction of 1 represents right; -1 represents left.
        self.fleet_direction = 1

        # Scoring.
        self.alien_points = 50

    def increase_speed(self):
        """Increase speed and score values to raise difficulty."""
        self.ship_speed *= self.speedup_scale
        self.bullet_speed *= self.speedup_scale
        self.alien_speed *= self.speedup_scale
        self.alien_points = int(self.alien_points * self.score_scale)