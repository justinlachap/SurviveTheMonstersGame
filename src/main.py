import os
from sys import exit

import pygame

from assets import load_generated
from game import Game
from static.csts import *


def main():
    os.environ['SDL_VIDEO_WINDOW_POS'] = '%d,%d' % (SCREEN_POS, SCREEN_POS)
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(GAME_TITLE)
    pygame.display.set_icon(load_generated('items/shield'))
    clock = pygame.time.Clock()
    game = Game()
    while True:
        dt = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if game.state in ('playing', 'paused'):
                    game.store_score()
                pygame.quit()
                exit()
            game.handle(event)
        game.update(dt, pygame.key.get_pressed())
        game.draw(screen)
        pygame.display.update()


if __name__ == '__main__':
    main()
