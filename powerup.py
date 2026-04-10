import pygame
from pygame.sprite import Sprite


class PowerUp(Sprite):
    """A falling pickup that grants temporary player bonuses."""

    def __init__(self, ai_game, center, power_type):
        super().__init__()
        self.screen = ai_game.screen
        self.settings = ai_game.settings
        self.power_type = power_type

        self.rect = pygame.Rect(0, 0, 24, 24)
        self.rect.center = center
        self.y = float(self.rect.y)

    def update(self):
        """Move the power-up down the screen."""
        self.y += self.settings.powerup_fall_speed
        self.rect.y = int(self.y)

    def draw(self):
        """Draw the power-up with a color based on its type."""
        if self.power_type == "rapid_fire":
            color = (220, 70, 70)
        else:
            color = (65, 130, 220)

        pygame.draw.ellipse(self.screen, color, self.rect)
        pygame.draw.ellipse(self.screen, (255, 255, 255), self.rect, 2)
