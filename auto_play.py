import pygame

from alien_invasion import AlienInvasion


def main():
    """Launch the game and start with autopilot enabled."""
    game = AlienInvasion()
    game.bot_enabled = True
    game.autoplay_mode = True
    game.autoplay_restart_on_powerup_depleted = False
    game.start_new_game()
    game._show_popup("Autoplay Started", (20, 110, 60))
    pygame.mouse.set_visible(False)
    game.run_game()


if __name__ == '__main__':
    main()
