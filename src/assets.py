"""Loads the images and the sounds, only once each."""
import os
from functools import lru_cache

import pygame

from static.csts import *

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
FANTASY = os.path.join('Monster_Creatures_Fantasy(Version 1.3)', 'Monster_Creatures_Fantasy(Version 1.3)')
WARRIOR = os.path.join('Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites')
FOREST = os.path.join('Free Pixel Art Forest', 'Free Pixel Art Forest')


def scaled(image, scale):
    return pygame.transform.scale(image, (round(image.get_width() * scale), round(image.get_height() * scale)))


@lru_cache(maxsize=None)
def load_image(path, scale=1.0):
    return scaled(pygame.image.load(os.path.join(ASSETS, path)).convert_alpha(), scale)


def flipped(images):
    return [pygame.transform.flip(image, True, False) for image in images]


@lru_cache(maxsize=None)
def load_tiles(folder, count, scale):
    """Reads tile000.png, tile001.png..."""
    return [load_image(os.path.join(folder, 'tile{:03}.png'.format(i)), scale) for i in range(count)]


@lru_cache(maxsize=None)
def load_sheet(path, scale):
    """Cuts an image made of square sprites placed side by side."""
    sheet = load_image(path)
    size = sheet.get_height()
    return [scaled(sheet.subsurface((x, 0, size, size)), scale) for x in range(0, sheet.get_width() - size + 1, size)]


def load_generated(name, scale=2):
    return load_image(os.path.join('generated', name + '.png'), scale)


def load_animation(name, count):
    return [load_generated(name + str(i)) for i in range(count)]


@lru_cache(maxsize=None)
def load_sound(name):
    return pygame.mixer.Sound(os.path.join(ASSETS, *name.split('/')))


class Sounds:
    """Plays the sounds, or nothing when they are muted or when the computer has no audio output."""
    muted = False

    @classmethod
    def play(cls, name):
        if pygame.mixer.get_init() and not cls.muted:
            load_sound(name if '.' in name else 'generated/sounds/{}.wav'.format(name)).play()

    @classmethod
    def set_running(cls, is_running):
        """The steps are heard in a loop, as long as the player runs."""
        if not pygame.mixer.get_init():
            return
        is_running = is_running and not cls.muted
        if is_running and not pygame.mixer.music.get_busy():
            pygame.mixer.music.load(os.path.join(ASSETS, 'sounds', 'run.wav'))
            pygame.mixer.music.play(-1)
        elif not is_running and pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()


@lru_cache(maxsize=None)
def get_font(size):
    return pygame.font.Font(pygame.font.match_font(DEFAULT_FONT_FAMILY), size)


@lru_cache(maxsize=512)
def render_text(text, size, color=COLOR_WHITE):
    """White text with a thin shadow, to stay readable on every background."""
    font = get_font(size)
    front, shadow = font.render(text, True, color), font.render(text, True, COLOR_BLACK)
    image = pygame.Surface((front.get_width() + 2, front.get_height() + 2), pygame.SRCALPHA)
    image.blit(shadow, (2, 2))
    image.blit(front, (0, 0))
    return image


def draw_text(surf, text, size, color=COLOR_WHITE, **position):
    """position: any pygame.Rect attribute, such as center=(x, y) or topleft=(x, y)"""
    image = render_text(text, size, color)
    surf.blit(image, image.get_rect(**position))
