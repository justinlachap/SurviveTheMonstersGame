"""Draws the tiles, items, backgrounds and sounds made for this game into src/assets/generated.

Only needed to change how they look or sound: python tools/make_assets.py
"""
import array
import math
import os
import random
import wave

import pygame

OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'assets', 'generated')
SIZE = 24  # A tile is drawn on 24 pixels, then shown twice as big
BG_WIDTH, BG_HEIGHT = 464, 317

THEMES = {
    'forest': dict(dark=(24, 20, 30), fill=(46, 35, 42), light=(66, 50, 52), top=(46, 112, 58), top_light=(112, 184, 84),
                   plank=(110, 76, 50), brick=(104, 80, 66), liquid=(40, 90, 120), liquid_light=(120, 190, 210)),
    'caves': dict(dark=(22, 16, 38), fill=(50, 40, 74), light=(74, 60, 102), top=(34, 128, 124), top_light=(98, 230, 200),
                  plank=(96, 72, 120), brick=(96, 78, 130), liquid=(72, 150, 60), liquid_light=(180, 240, 110)),
    'peaks': dict(dark=(34, 44, 70), fill=(68, 84, 116), light=(96, 116, 150), top=(196, 216, 238), top_light=(250, 253, 255),
                  plank=(150, 190, 220), brick=(104, 128, 168), liquid=(30, 70, 120), liquid_light=(150, 200, 240)),
    'castle': dict(dark=(30, 22, 32), fill=(84, 72, 88), light=(112, 98, 114), top=(110, 96, 104), top_light=(158, 142, 146),
                   plank=(96, 60, 46), brick=(112, 60, 60), liquid=(214, 70, 24), liquid_light=(255, 200, 70)),
}


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def new(width=SIZE, height=SIZE):
    return pygame.Surface((width, height), pygame.SRCALPHA)


def save(image, *name):
    path = os.path.join(OUTPUT, *name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pygame.image.save(image, path)


# --- Tiles -------------------------------------------------------------------------------------

def draw_fill(theme, c, rng):
    image = new()
    image.fill(c['fill'])
    if theme == 'castle':
        for row in range(4):
            y = row * 6
            pygame.draw.line(image, c['dark'], (0, y + 5), (SIZE, y + 5))
            for x in range(0 if row % 2 else 6, SIZE, 12):
                pygame.draw.line(image, c['dark'], (x, y), (x, y + 5))
                image.set_at(((x + 2) % SIZE, y + 1), c['light'])
                image.set_at(((x + 3) % SIZE, y + 1), c['light'])
        return image
    for _ in range(9):
        x, y = rng.randrange(SIZE - 4), rng.randrange(SIZE - 3)
        width = rng.randrange(2, 5)
        pygame.draw.rect(image, c['light'], (x, y, width, 1))
        pygame.draw.rect(image, c['dark'], (x, y + 2, width, 1))
    for _ in range(14):
        image.set_at((rng.randrange(SIZE), rng.randrange(SIZE)), rng.choice((c['dark'], c['light'])))
    return image


def draw_top(theme, c, rng):
    image = draw_fill(theme, c, rng)
    if theme == 'castle':
        pygame.draw.rect(image, c['top'], (0, 0, SIZE, 5))
        pygame.draw.line(image, c['top_light'], (0, 0), (SIZE, 0))
        pygame.draw.line(image, c['dark'], (0, 5), (SIZE, 5))
        pygame.draw.line(image, c['dark'], (11, 1), (11, 4))
        return image
    for x in range(SIZE):
        depth = 5 + rng.randrange(4)
        pygame.draw.line(image, c['top'], (x, 0), (x, depth))
        pygame.draw.line(image, c['top_light'], (x, 0), (x, 1 + rng.randrange(2)))
        image.set_at((x, depth + 1), c['dark'])
    return image


def draw_platform(c):
    image = new()
    pygame.draw.rect(image, c['plank'], (0, 0, SIZE, 7))
    pygame.draw.line(image, mix(c['plank'], (255, 255, 255), 0.45), (0, 0), (SIZE, 0))
    pygame.draw.line(image, mix(c['plank'], (0, 0, 0), 0.5), (0, 6), (SIZE, 6))
    for x in (7, 19):
        pygame.draw.line(image, mix(c['plank'], (0, 0, 0), 0.4), (x, 1), (x, 5))
    return image


def draw_brick(c):
    image = new()
    image.fill(c['brick'])
    light, dark = mix(c['brick'], (255, 255, 255), 0.3), mix(c['brick'], (0, 0, 0), 0.55)
    for row in range(3):
        y = row * 8
        pygame.draw.line(image, light, (0, y), (SIZE, y))
        pygame.draw.line(image, dark, (0, y + 7), (SIZE, y + 7))
        for x in ((7, 19) if row % 2 else (0, 13)):
            pygame.draw.line(image, dark, (x, y), (x, y + 7))
    return image


def draw_rune_block(shine, used=False):
    image = new()
    base = (92, 84, 88) if used else (196, 140, 44)
    light, dark = mix(base, (255, 255, 255), 0.45), mix(base, (0, 0, 0), 0.5)
    image.fill(base)
    pygame.draw.rect(image, dark, (0, 0, SIZE, SIZE), 1)
    pygame.draw.line(image, light, (1, 1), (SIZE - 2, 1))
    pygame.draw.line(image, light, (1, 1), (1, SIZE - 2))
    for corner in ((3, 3), (20, 3), (3, 20), (20, 20)):
        image.set_at(corner, dark)
    if not used:
        # A sword rune, the mark of this game's surprise blocks
        rune = mix((120, 70, 20), (255, 250, 200), shine)
        pygame.draw.line(image, rune, (12, 4), (12, 15), 2)
        pygame.draw.line(image, rune, (8, 15), (16, 15), 2)
        pygame.draw.line(image, rune, (12, 17), (12, 19), 2)
    return image


def draw_spikes(c):
    image = new()
    for x in range(0, SIZE, 8):
        pygame.draw.polygon(image, (150, 156, 170), [(x, SIZE), (x + 4, 9), (x + 7, SIZE)])
        pygame.draw.line(image, (232, 236, 244), (x + 4, 9), (x + 1, SIZE - 1))
        pygame.draw.line(image, c['dark'], (x + 7, SIZE - 1), (x + 5, 14))
    return image


def draw_liquid(c, phase, is_surface):
    image = new()
    image.fill((*c['liquid'], 235))
    rng = random.Random(phase + 40)
    for _ in range(6):
        x, y = rng.randrange(SIZE - 3), rng.randrange(6, SIZE)
        pygame.draw.line(image, mix(c['liquid'], c['liquid_light'], 0.4), (x, y), (x + 2, y))
    if is_surface:
        image.fill((0, 0, 0, 0), (0, 0, SIZE, 6))
        for x in range(SIZE):
            y = 5 + round(1.5 * math.sin(2 * math.pi * (x / SIZE + phase / 4)))
            pygame.draw.line(image, (*c['liquid'], 235), (x, y), (x, 8))
            pygame.draw.line(image, c['liquid_light'], (x, y), (x, y + 1))
    return image


def make_tiles():
    for theme, c in THEMES.items():
        rng = random.Random(theme)
        for i in range(3):
            save(draw_fill(theme, c, rng), theme, 'fill{}.png'.format(i))
            save(draw_top(theme, c, rng), theme, 'top{}.png'.format(i))
        save(draw_platform(c), theme, 'platform.png')
        save(draw_brick(c), theme, 'brick.png')
        save(draw_spikes(c), theme, 'spikes.png')
        for phase in range(4):
            save(draw_liquid(c, phase, True), theme, 'surface{}.png'.format(phase))
            save(draw_liquid(c, phase, False), theme, 'liquid{}.png'.format(phase))
    for i, shine in enumerate((0, 0.35, 0.8, 0.35)):
        save(draw_rune_block(shine), 'items', 'block{}.png'.format(i))
    save(draw_rune_block(0, used=True), 'items', 'block_used.png')


# --- Items -------------------------------------------------------------------------------------

def make_items():
    for i, width in enumerate((12, 9, 4, 9)):
        coin = new(16, 16)
        box = pygame.Rect(0, 0, width, 13)
        box.center = (8, 8)
        pygame.draw.ellipse(coin, (140, 84, 16), box.inflate(2, 2))
        pygame.draw.ellipse(coin, (244, 190, 50), box)
        pygame.draw.line(coin, (255, 246, 190), (box.x + width // 3, 5), (box.x + width // 3, 10))
        save(coin, 'items', 'coin{}.png'.format(i))

    def flask(color):
        image = new(16, 20)
        pygame.draw.rect(image, (150, 104, 60), (6, 0, 4, 3))
        pygame.draw.rect(image, (210, 226, 236), (6, 3, 4, 4))
        pygame.draw.circle(image, (210, 226, 236), (8, 13), 7)
        pygame.draw.circle(image, color, (8, 13), 5)
        pygame.draw.rect(image, mix(color, (255, 255, 255), 0.7), (5, 10, 2, 3))
        return image
    save(flask((214, 44, 60)), 'items', 'potion.png')

    heart = new(16, 15)
    for y, (start, end) in enumerate(((2, 6), (1, 7), (0, 8), (0, 8), (0, 8), (0, 8), (1, 8), (2, 8), (3, 8), (4, 8), (5, 8), (6, 8), (7, 8))):
        pygame.draw.line(heart, (222, 40, 66), (start, y), (end - 1, y))
        pygame.draw.line(heart, (222, 40, 66), (15 - start, y), (16 - end, y))
    pygame.draw.rect(heart, (255, 190, 200), (3, 2, 2, 3))
    save(heart, 'items', 'heart.png')

    power = new(18, 24)
    pygame.draw.polygon(power, (110, 236, 255), [(9, 0), (12, 4), (11, 15), (7, 15), (6, 4)])
    pygame.draw.line(power, (235, 255, 255), (9, 2), (9, 14))
    pygame.draw.rect(power, (240, 190, 60), (3, 15, 12, 2))
    pygame.draw.rect(power, (120, 74, 44), (8, 17, 2, 5))
    save(power, 'items', 'power.png')

    shield = new(18, 20)
    pygame.draw.polygon(shield, (236, 200, 80), [(0, 2), (9, 0), (17, 2), (16, 12), (9, 19), (1, 12)])
    pygame.draw.polygon(shield, (70, 110, 210), [(2, 4), (9, 2), (15, 4), (14, 11), (9, 16), (3, 11)])
    pygame.draw.line(shield, (190, 216, 255), (9, 4), (9, 14))
    save(shield, 'items', 'shield.png')

    for i in range(2):
        flag = new(24, 48)
        pygame.draw.rect(flag, (170, 170, 184), (4, 2, 2, 46))
        pygame.draw.circle(flag, (244, 210, 90), (5, 2), 2)
        cloth = (90, 220, 120) if i else (120, 120, 134)
        pygame.draw.polygon(flag, cloth, [(6, 5), (21, 10), (6, 17)])
        save(flag, 'items', 'checkpoint{}.png'.format(i))

    for i in range(4):
        gate = new(40, 60)
        pygame.draw.rect(gate, (96, 90, 108), (0, 8, 40, 52), border_radius=16)
        pygame.draw.rect(gate, (150, 142, 160), (0, 8, 40, 52), 2, border_radius=16)
        for t in sorted((((j + i / 4) % 5) / 5 for j in range(5)), reverse=True):
            pygame.draw.rect(gate, mix((255, 244, 180), (240, 130, 40), t),
                             pygame.Rect(6, 14, 28, 46).inflate(-28 * (1 - t), -40 * (1 - t)), border_radius=10)
        save(gate, 'items', 'exit{}.png'.format(i))
        portal = new(32, 40)
        pygame.draw.ellipse(portal, (50, 24, 90), (0, 0, 32, 40))
        for j in range(4):
            t = ((j + i / 4) % 4) / 4
            box = pygame.Rect(0, 0, round(28 * t) + 2, round(36 * t) + 2)
            box.center = (16, 20)
            pygame.draw.ellipse(portal, mix((240, 200, 255), (130, 60, 220), t), box, 2)
        save(portal, 'items', 'portal{}.png'.format(i))

    for i, squash in enumerate((0, 5)):
        spring = new(SIZE, SIZE)
        pygame.draw.rect(spring, (232, 214, 190), (8, 12 + squash, 8, 12 - squash))
        pygame.draw.ellipse(spring, (186, 50, 120), (0, 4 + squash, 24, 14))
        pygame.draw.rect(spring, (0, 0, 0, 0), (0, 13 + squash, 7, 6))
        for x in (4, 11, 17):
            pygame.draw.rect(spring, (255, 200, 230), (x, 7 + squash, 3, 2))
        save(spring, 'items', 'spring{}.png'.format(i))

    ice = new()
    pygame.draw.polygon(ice, (150, 206, 240), [(0, 0), (24, 0), (22, 7), (15, 12), (8, 9), (2, 11)])
    pygame.draw.line(ice, (240, 252, 255), (0, 0), (24, 0))
    pygame.draw.line(ice, (90, 150, 200), (9, 1), (12, 7))
    save(ice, 'items', 'crumbling.png')

    crown = new(22, 12)
    pygame.draw.polygon(crown, (244, 196, 60), [(0, 11), (0, 2), (5, 7), (11, 0), (17, 7), (21, 2), (21, 11)])
    pygame.draw.rect(crown, (176, 116, 24), (0, 10, 22, 2))
    for x, color in ((4, (220, 50, 70)), (11, (80, 190, 240)), (17, (220, 50, 70))):
        pygame.draw.rect(crown, color, (x - 1, 7, 2, 2))
    save(crown, 'items', 'crown.png')

    wave_image = new(26, 40)
    pygame.draw.ellipse(wave_image, (60, 220, 255), (-14, 0, 40, 40))
    pygame.draw.ellipse(wave_image, (225, 255, 255), (-16, 3, 38, 34))
    pygame.draw.ellipse(wave_image, (0, 0, 0, 0), (-24, 2, 40, 36))
    save(wave_image, 'items', 'wave.png')

    shock = new(24, 26)
    for x, height in ((0, 10), (4, 18), (8, 26), (12, 20), (16, 13), (20, 7)):
        pygame.draw.rect(shock, (190, 40, 50), (x, 26 - height, 4, height))
        pygame.draw.rect(shock, (255, 170, 90), (x + 1, 26 - height + 4, 2, height))
    save(shock, 'items', 'shock.png')


# --- Backgrounds: every layer repeats horizontally ----------------------------------------------

def ridge(rng, base, amplitudes):
    waves = [(k, a, rng.random() * 2 * math.pi) for k, a in amplitudes]
    return [base + sum(a * math.sin(2 * math.pi * k * x / BG_WIDTH + p) for k, a, p in waves) for x in range(BG_WIDTH)]


def gradient(top, bottom):
    image = pygame.Surface((BG_WIDTH, BG_HEIGHT))
    # A few flat bands, like the sky of the forest
    for y in range(BG_HEIGHT):
        pygame.draw.line(image, mix(top, bottom, (y // 20) * 20 / BG_HEIGHT), (0, y), (BG_WIDTH, y))
    return image


def repeated(image, draw, x):
    for offset in (-BG_WIDTH, 0, BG_WIDTH):
        draw(image, x + offset)


def make_caves():
    rng = random.Random(7)
    save(gradient((26, 18, 50), (62, 46, 104)), 'caves', 'bg0.png')
    for n, (color, base, glow) in enumerate((((44, 34, 78), 70, (70, 96, 150)), ((32, 24, 60), 45, (60, 190, 180)), ((20, 15, 40), 22, (120, 250, 210)))):
        image = new(BG_WIDTH, BG_HEIGHT)
        ceiling = ridge(rng, base, ((2, 12), (5, 8), (11, 5)))
        floor = ridge(rng, BG_HEIGHT - base, ((3, 12), (4, 8), (13, 3)))
        for x in range(BG_WIDTH):
            pygame.draw.line(image, color, (x, 0), (x, ceiling[x]))
            pygame.draw.line(image, color, (x, floor[x]), (x, BG_HEIGHT))
        for _ in range(12 - 2 * n):
            width, height = rng.randrange(8, 20), rng.randrange(25, 95)
            x = rng.randrange(BG_WIDTH)
            y = ceiling[x] - 8
            repeated(image, lambda s, px: pygame.draw.polygon(s, color, [(px - width // 2, y), (px + width // 2, y), (px, y + height)]), x)
        for _ in range(4):
            x, width = rng.randrange(BG_WIDTH), rng.randrange(16, 34)
            repeated(image, lambda s, px: pygame.draw.polygon(s, color, [
                (px - width, 0), (px + width, 0), (px + width // 3, 130), (px + width // 2, BG_HEIGHT), (px - width // 2, BG_HEIGHT), (px - width // 3, 130)]), x)
        for _ in range(7):
            x, size = rng.randrange(BG_WIDTH), rng.randrange(5, 9 + 4 * n)
            y = floor[x]
            def mushroom(s, px):
                pygame.draw.rect(s, mix(color, glow, 0.35), (px - 1, y - 2 * size, 3, 2 * size + 4))
                pygame.draw.ellipse(s, mix(color, glow, 0.75), (px - size, y - 2 * size - size // 2, 2 * size, size))
                pygame.draw.line(s, glow, (px - size // 2, y - 2 * size - size // 4), (px + size // 2, y - 2 * size - size // 4))
            repeated(image, mushroom, x)
        save(image, 'caves', 'bg{}.png'.format(n + 1))


def make_peaks():
    rng = random.Random(21)
    sky = gradient((86, 116, 176), (214, 206, 220))
    pygame.draw.circle(sky, (250, 240, 226), (350, 70), 22)
    save(sky, 'peaks', 'bg0.png')
    for n, (color, snow, count, low, high) in enumerate((((138, 156, 196), (208, 218, 238), 5, 90, 150), ((98, 118, 164), (232, 238, 250), 4, 130, 200))):
        image = new(BG_WIDTH, BG_HEIGHT)
        for i in range(count):
            x, top = i * BG_WIDTH // count + rng.randrange(-20, 20), rng.randrange(low, high)
            half = (BG_HEIGHT - top) * 0.62
            jag = [rng.randrange(-5, 6) for _ in range(6)]
            def mountain(s, px):
                pygame.draw.polygon(s, color, [(px, top), (px + half, BG_HEIGHT), (px - half, BG_HEIGHT)])
                pygame.draw.polygon(s, mix(color, (20, 30, 70), 0.18), [(px, top), (px + half, BG_HEIGHT), (px + half * 0.15, BG_HEIGHT), (px + 6, top + 60)])
                pygame.draw.polygon(s, snow, [(px, top), (px + 26, top + 42), (px + 14, top + 34 + jag[0]), (px + 5, top + 46 + jag[1]),
                                             (px - 6, top + 33 + jag[2]), (px - 15, top + 44 + jag[3]), (px - 26, top + 42)])
            repeated(image, mountain, x)
        save(image, 'peaks', 'bg{}.png'.format(n + 1))
    image = new(BG_WIDTH, BG_HEIGHT)
    ground = ridge(rng, 268, ((1, 8), (3, 6)))
    for _ in range(26):
        x, height = rng.randrange(BG_WIDTH), rng.randrange(40, 86)
        y = ground[x] + 6
        def pine(s, px):
            for k in range(4):
                w, t = height * (0.12 + 0.07 * k), y - height + k * height * 0.22
                pygame.draw.polygon(s, (52, 74, 106), [(px, t), (px + w, t + height * 0.32), (px - w, t + height * 0.32)])
                pygame.draw.line(s, (196, 212, 236), (px, t), (px - w * 0.7, t + height * 0.23), 2)
        repeated(image, pine, x)
    for x in range(BG_WIDTH):
        pygame.draw.line(image, (166, 186, 216), (x, ground[x]), (x, BG_HEIGHT))
    save(image, 'peaks', 'bg3.png')


def make_castle():
    rng = random.Random(3)
    sky = gradient((30, 14, 36), (120, 36, 40))
    pygame.draw.circle(sky, (240, 196, 160), (120, 80), 26)
    pygame.draw.circle(sky, (214, 160, 134), (128, 74), 5)
    save(sky, 'castle', 'bg0.png')
    towers = new(BG_WIDTH, BG_HEIGHT)
    color = (46, 22, 42)
    for i in range(7):
        x, width, top = i * BG_WIDTH // 7, rng.randrange(26, 46), rng.randrange(80, 180)
        def tower(s, px):
            pygame.draw.rect(s, color, (px, top, width, BG_HEIGHT))
            pygame.draw.polygon(s, color, [(px - 5, top), (px + width / 2, top - 44), (px + width + 5, top)])
            for y in range(top + 14, BG_HEIGHT, 34):
                pygame.draw.rect(s, (236, 150, 60), (px + width // 2 - 2, y, 4, 8))
        repeated(towers, tower, x)
    save(towers, 'castle', 'bg1.png')
    wall = new(BG_WIDTH, BG_HEIGHT)
    base = (38, 28, 40)
    wall.fill(base)
    for row in range(BG_HEIGHT // 8 + 1):
        pygame.draw.line(wall, (28, 20, 30), (0, row * 8), (BG_WIDTH, row * 8))
        for x in range(8 * (row % 2), BG_WIDTH, 16):
            pygame.draw.line(wall, (28, 20, 30), (x, row * 8), (x, row * 8 + 8))
            if rng.random() < 0.06:
                pygame.draw.rect(wall, (50, 38, 52), (x + 1, row * 8 + 1, 15, 7))
    for x in range(58, BG_WIDTH, 116):
        pygame.draw.rect(wall, (24, 16, 26), (x - 26, 62, 52, 128), border_radius=26)
        wall.fill((0, 0, 0, 0), (x - 21, 90, 42, 94))
        pygame.draw.circle(wall, (0, 0, 0, 0), (x, 90), 21)
        pygame.draw.rect(wall, (24, 16, 26), (x - 1, 68, 3, 118))
        pygame.draw.rect(wall, (24, 16, 26), (x - 21, 126, 42, 3))
    for x in range(0, BG_WIDTH, 116):
        def column(s, px):
            pygame.draw.rect(s, (58, 44, 58), (px - 9, 0, 18, BG_HEIGHT))
            pygame.draw.rect(s, (78, 60, 74), (px - 9, 0, 4, BG_HEIGHT))
            pygame.draw.polygon(s, (130, 24, 40), [(px - 7, 50), (px + 7, 50), (px + 7, 116), (px, 106), (px - 7, 116)])
            pygame.draw.rect(s, (226, 178, 70), (px - 2, 70, 4, 14))
            pygame.draw.rect(s, (226, 178, 70), (px - 5, 80, 10, 2))
        repeated(wall, column, x)
    save(wall, 'castle', 'bg2.png')


# --- Sounds ------------------------------------------------------------------------------------

def tone(name, notes, volume=0.3, noise=0.0):
    """notes: list of (start frequency, end frequency, seconds)"""
    rate, samples, phase, rng = 22050, array.array('h'), 0.0, random.Random(name)
    for start, end, length in notes:
        count = int(rate * length)
        for i in range(count):
            t = i / count
            phase += (start + (end - start) * t) / rate
            value = (0.6 if phase % 1 < 0.5 else -0.6) + 0.4 * math.sin(2 * math.pi * phase)
            value = value * (1 - noise) + rng.uniform(-1, 1) * noise
            fade = min(1, i / 60) * (1 - t) ** 0.7
            samples.append(int(32767 * volume * fade * value))
    path = os.path.join(OUTPUT, 'sounds', name + '.wav')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(rate)
        file.writeframes(samples.tobytes())


def make_sounds():
    tone('jump', [(260, 560, 0.14)], 0.16)
    tone('spring', [(200, 900, 0.25)], 0.2)
    tone('coin', [(988, 988, 0.05), (1319, 1319, 0.18)], 0.16)
    tone('potion', [(440, 440, 0.08), (554, 554, 0.08), (659, 880, 0.2)], 0.2)
    tone('power', [(330, 660, 0.12), (440, 880, 0.12), (660, 1320, 0.25)], 0.2)
    tone('life', [(523, 523, 0.09), (659, 659, 0.09), (784, 784, 0.09), (1047, 1047, 0.25)], 0.2)
    tone('hurt', [(320, 110, 0.22)], 0.28, 0.35)
    tone('hit', [(190, 80, 0.12)], 0.3, 0.6)
    tone('break', [(150, 60, 0.2)], 0.3, 0.8)
    tone('explosion', [(110, 40, 0.35)], 0.32, 0.85)
    tone('checkpoint', [(587, 587, 0.1), (880, 880, 0.25)], 0.2)
    tone('portal', [(700, 200, 0.18), (200, 900, 0.22)], 0.16)
    tone('roar', [(95, 45, 0.8)], 0.42, 0.45)
    tone('win', [(523, 523, 0.13), (659, 659, 0.13), (784, 784, 0.13), (1047, 1047, 0.45)], 0.22)
    tone('lose', [(392, 392, 0.2), (330, 330, 0.2), (262, 200, 0.6)], 0.22)


if __name__ == '__main__':
    pygame.init()
    make_tiles()
    make_items()
    make_caves()
    make_peaks()
    make_castle()
    make_sounds()
    print('Assets written to', os.path.normpath(OUTPUT))
