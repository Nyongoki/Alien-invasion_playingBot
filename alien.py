import pygame
import math
from pathlib import Path

from pygame.sprite import Sprite


class Alien(Sprite):
    """A class to represent a single alien in the fleet."""

    def __init__(self, ai_game, alien_type="normal"):
        """Initialize the alien and set its starting position."""
        super().__init__()
        self.screen = ai_game.screen
        self.settings = ai_game.settings
        self.ai_game = ai_game
        self.alien_type = alien_type

        # Load the alien image and set its rect attribute.
        image_path = Path(__file__).resolve().parent / "images" / "alien.bmp"
        self.image = pygame.image.load(str(image_path))

        if self.alien_type == "boss":
            width = int(self.image.get_width() * 2.2)
            height = int(self.image.get_height() * 2.2)
            self.image = pygame.transform.smoothscale(self.image, (width, height))

        self.rect = self.image.get_rect()

        # Start each new alien near the top left of the screen.
        self.rect.x = self.rect.width
        self.rect.y = self.rect.height

        # Store the alien's exact horizontal position.
        self.x = float(self.rect.x)
        self.local_direction = 1

        base_points = self.settings.alien_points
        if self.alien_type == "swift":
            self.health = 1
            self.points = int(base_points * 1.2)
            self.speed_multiplier = 1.55
        elif self.alien_type == "tank":
            self.health = 3
            self.points = int(base_points * 2.5)
            self.speed_multiplier = 0.75
        elif self.alien_type == "zigzag":
            self.health = 1
            self.points = int(base_points * 1.5)
            self.speed_multiplier = 1.2
            self.zigzag_phase = self.rect.x / 40
            self.zigzag_amplitude = 26
        elif self.alien_type == "boss":
            self.health = 20
            self.points = int(base_points * 14)
            self.speed_multiplier = 0.65
            self.boss_direction = 1
        else:
            self.health = 1
            self.points = base_points
            self.speed_multiplier = 1.0

    def check_edges(self):
        """Return True if alien is at edge of screen."""
        screen_rect = self.screen.get_rect()
        return (self.rect.right >= screen_rect.right) or (self.rect.left <= 0)

    def update(self):
        """Move the alien right or left."""
        if self.alien_type == "boss":
            self.x += (
                self.settings.alien_speed
                * self.speed_multiplier
                * self.boss_direction
            )
            self.rect.x = self.x
            screen_rect = self.screen.get_rect()
            if self.rect.right >= screen_rect.right or self.rect.left <= 0:
                self.boss_direction *= -1
                self.rect.y += self.settings.fleet_drop_speed * 0.6
        elif self.ai_game.wave_style == "boss":
            self.x += (
                self.settings.alien_speed
                * self.speed_multiplier
                * self.local_direction
            )
            self.rect.x = self.x
            screen_rect = self.screen.get_rect()
            if self.rect.right >= screen_rect.right:
                self.rect.right = screen_rect.right
                self.x = float(self.rect.x)
                self.local_direction = -1
            elif self.rect.left <= 0:
                self.rect.left = 0
                self.x = float(self.rect.x)
                self.local_direction = 1
        elif self.alien_type == "zigzag":
            self.x += (
                self.settings.alien_speed
                * self.speed_multiplier
                * self.settings.fleet_direction
            )
            wave = math.sin(pygame.time.get_ticks() / 180 + self.zigzag_phase)
            self.rect.x = int(self.x + wave * self.zigzag_amplitude)
        else:
            self.x += (
                self.settings.alien_speed
                * self.speed_multiplier
                * self.settings.fleet_direction
            )
            self.rect.x = self.x

    def take_damage(self, amount=1):
        """Apply damage and return True if this alien should be destroyed."""
        self.health -= amount
        return self.health <= 0