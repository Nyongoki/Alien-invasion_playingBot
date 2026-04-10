import pygame.font
from pygame.sprite import Group

from ship import Ship


class Scoreboard:
    """A class to report scoring information."""

    def __init__(self, ai_game):
        """Initialize scorekeeping attributes."""
        self.ai_game = ai_game
        self.screen = ai_game.screen
        self.screen_rect = self.screen.get_rect()
        self.settings = ai_game.settings
        self.stats = ai_game.stats

        # Font settings for scoring information.
        self.text_color = (30, 30, 30)
        self.font = pygame.font.SysFont(None, 48)

        # Prepare the initial score images.
        self.prep_score()
        self.prep_high_score()
        self.prep_level()
        self.prep_wave()
        self.prep_combo()
        self.prep_powerup_status()
        self.prep_ships()

    def prep_score(self):
        """Turn the score into a rendered image."""
        rounded_score = round(self.stats.score, -1)
        score_str = f"{rounded_score:,}"
        self.score_image = self.font.render(score_str, True,
                self.text_color, self.settings.bg_color)

        # Display the score at the top right of the screen.
        self.score_rect = self.score_image.get_rect()
        self.score_rect.right = self.screen_rect.right - 20
        self.score_rect.top = 20

    def prep_high_score(self):
        """Turn the high score into a rendered image."""
        high_score = round(self.stats.high_score, -1)
        high_score_str = f"{high_score:,}"
        self.high_score_image = self.font.render(high_score_str, True,
                self.text_color, self.settings.bg_color)
        
        # Center the high score at the top of the screen.
        self.high_score_rect = self.high_score_image.get_rect()
        self.high_score_rect.centerx = self.screen_rect.centerx
        self.high_score_rect.top = self.score_rect.top

    def prep_level(self):
        """Turn the level into a rendered image."""
        level_str = str(self.stats.level)
        self.level_image = self.font.render(level_str, True,
                self.text_color, self.settings.bg_color)

        # Position the level below the score.
        self.level_rect = self.level_image.get_rect()
        self.level_rect.right = self.score_rect.right
        self.level_rect.top = self.score_rect.bottom + 10

    def prep_wave(self):
        """Turn the wave number into a rendered image."""
        wave_text = f"Wave {self.stats.wave}"
        self.wave_image = self.font.render(wave_text, True,
                self.text_color, self.settings.bg_color)
        self.wave_rect = self.wave_image.get_rect()
        self.wave_rect.right = self.score_rect.right
        self.wave_rect.top = self.level_rect.bottom + 10

    def prep_combo(self):
        """Turn combo information into a rendered image."""
        if self.stats.combo_count > 1:
            combo_text = (
                f"Combo x{self.stats.combo_multiplier}"
                f" ({self.stats.combo_count})"
            )
        else:
            combo_text = "Combo x1"
        self.combo_image = self.font.render(combo_text, True,
                self.text_color, self.settings.bg_color)
        self.combo_rect = self.combo_image.get_rect()
        self.combo_rect.right = self.score_rect.right
        self.combo_rect.top = self.wave_rect.bottom + 10

    def prep_powerup_status(self):
        """Render status text for temporary power-ups."""
        status_parts = []
        if self.ai_game.is_rapid_fire_active():
            status_parts.append("Rapid Fire")
        if self.ai_game.is_shield_active():
            status_parts.append("Shield")

        if status_parts:
            status_text = " | ".join(status_parts)
        else:
            status_text = "No power-up"

        self.powerup_image = self.font.render(status_text, True,
                self.text_color, self.settings.bg_color)
        self.powerup_rect = self.powerup_image.get_rect()
        self.powerup_rect.left = 20
        self.powerup_rect.top = 20

    def prep_ships(self):
        """Show how many ships are left."""
        self.ships = Group()
        for ship_number in range(self.stats.ships_left):
            ship = Ship(self.ai_game)
            ship.rect.x = 10 + ship_number * ship.rect.width
            ship.rect.y = 10
            self.ships.add(ship)

    def check_high_score(self):
        """Check to see if there's a new high score."""
        if self.stats.score > self.stats.high_score:
            self.stats.high_score = self.stats.score
            self.prep_high_score()

    def show_score(self):
        """Draw scores, level, and ships to the screen."""
        self.screen.blit(self.powerup_image, self.powerup_rect)
        self.screen.blit(self.score_image, self.score_rect)
        self.screen.blit(self.high_score_image, self.high_score_rect)
        self.screen.blit(self.level_image, self.level_rect)
        self.screen.blit(self.wave_image, self.wave_rect)
        self.screen.blit(self.combo_image, self.combo_rect)
        self.ships.draw(self.screen)
