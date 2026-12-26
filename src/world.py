"""A level: its rooms, read from a text file, and everything that lives in them."""
import math
import os
from random import choice, random, uniform

import pygame

from assets import FOREST, Sounds, draw_text, load_animation, load_generated, load_image
from monster import MONSTERS, SkeletonKing, SwordWave
from physics import Body, CrumblingPlatform, Platform
from player import draw_health_bar
from static.csts import *

LEVELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'levels')
LEVEL_FILES = sorted(name for name in os.listdir(LEVELS) if name.endswith('.txt'))

SOLID = set('#B?!*DLU')
THIN = '='
SPIKES = '^'
LIQUID = '~'
SPRING = 'T'
# What comes out of each surprise block
BLOCKS = {'?': 'coin', '!': 'potion', '*': 'power', 'D': 'shield', 'L': 'heart'}
ITEMS = {'o': 'coin', 'h': 'potion'}


class Item(Body):
    """A bonus to collect. It floats when it belongs to the level, and falls when it comes from a block or a monster."""

    def __init__(self, kind, x, bottom, pops=False):
        super().__init__(x, bottom, 28, 28)
        self.kind = kind
        self.falls = pops
        self.time = uniform(0, 1)
        self.age = 0
        if pops:
            self.vy, self.vx = -480, uniform(-50, 50)
        self.is_gone = False

    def update(self, room, dt):
        self.time += dt
        self.age += dt
        if self.falls:
            self.vy = min(self.vy + GRAVITY / 2 * dt, 500)
            if self.on_ground:
                self.vx = 0
            self.move(room, dt)

    def draw(self, surf, camera_x):
        name = 'items/coin{}'.format(int(self.time * 9) % 4) if self.kind == 'coin' else 'items/' + self.kind
        image = load_generated(name)
        y = self.bottom + LEVEL_TOP - (0 if self.falls else 4 + 4 * math.sin(self.time * 4))
        surf.blit(image, image.get_rect(midbottom=(round(self.center_x - camera_x), round(y))))


class Particle:
    def __init__(self, x, y, color):
        self.x, self.y, self.color = x, y, color
        self.vx, self.vy = uniform(-190, 190), uniform(-330, -40)
        self.time = uniform(0.3, 0.6)

    def update(self, dt):
        self.time -= dt
        self.vy += 1100 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surf, camera_x):
        surf.fill(self.color, (round(self.x - camera_x), round(self.y) + LEVEL_TOP, 6, 6))


class FloatingText:
    def __init__(self, text, x, y, color=COLOR_WHITE):
        self.text, self.x, self.y, self.color = text, x, y, color
        self.time = 0.8

    def update(self, dt):
        self.time -= dt
        self.y -= 45 * dt

    def draw(self, surf, camera_x):
        draw_text(surf, self.text, DEFAULT_FONT_SIZE, self.color, center=(round(self.x - camera_x), round(self.y) + LEVEL_TOP))


class Room:
    """
    Built from lines of text, one character per tile:
      #  ground       =  thin platform      B  brick, broken by the sword or the head
      ^  spikes       ~  water, lava...     T  mushroom to bounce on
      >  platform moving sideways   v  platform moving up and down   x  crumbling platform
      ?  !  *  D  L   surprise blocks: coin, potion, power, shield, life
      o  coin         h  potion
      g  goblin       s  skeleton           m  mushroom        e  flying eye        K  the boss
      P  start        C  checkpoint         F  way out         A  middle of the arena
      1 to 9   portals: two portals with the same number lead to each other
    """

    def __init__(self, lines, theme, difficulty):
        self.theme = theme
        self.difficulty = difficulty
        self.columns = max(len(line) for line in lines)
        self.grid = [list(line.ljust(self.columns, '.')) for line in lines]
        assert len(self.grid) == ROWS, 'A room needs {} lines, not {}'.format(ROWS, len(self.grid))
        self.width = self.columns * TILE
        self.platforms, self.monsters, self.items = [], [], []
        self.projectiles, self.waves, self.effects = [], [], []
        self.portals, self.checkpoints = {}, []
        self.start, self.exit, self.arena_x, self.boss_position = None, None, None, None
        self.spring_times = {}
        self.time = 0
        for row, line in enumerate(self.grid):
            for column, char in enumerate(line):
                self.read(char, column, row)

    def read(self, char, column, row):
        x, bottom = (column + 0.5) * TILE, (row + 1) * TILE
        if char in SOLID or char in (THIN, SPIKES, LIQUID, SPRING, '.', ' '):
            return
        self.grid[row][column] = '.'
        if char == 'K':
            self.boss_position = x, bottom
        elif char in MONSTERS:
            self.monsters.append(MONSTERS[char](x, bottom, self.difficulty))
        elif char in ITEMS:
            self.items.append(Item(ITEMS[char], x, bottom - 8))
        elif char == '>':
            self.platforms.append(Platform(column, row, move_x=4 * TILE))
        elif char == 'v':
            # Never low enough to plunge whoever stands on it into the pit
            self.platforms.append(Platform(column, min(row, ROWS - 7), move_y=4 * TILE))
        elif char == 'x':
            self.platforms.append(CrumblingPlatform(column, row))
        elif char.isdigit():
            self.portals[char] = x, bottom
        elif char == 'P':
            self.start = x, bottom
        elif char == 'C':
            self.checkpoints.append((x, bottom))
        elif char == 'F':
            self.exit = x, bottom
        elif char == 'A':
            self.arena_x = x
        else:
            raise ValueError('Unknown tile {!r} at column {}, line {}'.format(char, column, row))

    # --- Tiles ---

    def tile(self, column, row):
        if 0 <= column < self.columns and 0 <= row < ROWS:
            return self.grid[row][column]
        return '.'

    def is_solid(self, column, row):
        # The sides of the room are walls, even above the screen
        return not 0 <= column < self.columns or self.tile(column, row) in SOLID

    def is_thin(self, column, row):
        return self.tile(column, row) == THIN

    def is_dangerous(self, column, row):
        return self.tile(column, row) in (SPIKES, LIQUID)

    def has_floor_below(self, body):
        """Tells whether a body standing on a thin platform can go down without falling into a pit or on spikes."""
        def is_safe(column):
            for row in range(math.floor(body.bottom / TILE) + 1, ROWS):
                if self.is_solid(column, row) or self.is_thin(column, row):
                    return True
                if self.is_dangerous(column, row):
                    return False
            return False
        return all(is_safe(column) for column in body.columns())

    def is_icy(self, body):
        return self.theme == 'peaks'

    def tiles_around(self, rect):
        for row in range(rect.top // TILE, (rect.bottom - 1) // TILE + 1):
            for column in range(rect.left // TILE, (rect.right - 1) // TILE + 1):
                yield column, row, self.tile(column, row)

    def danger(self, body):
        """Returns the most dangerous tile touched by the body: LIQUID, SPIKES or None."""
        rect, found = body.rect, None
        for column, row, char in self.tiles_around(rect):
            if char == LIQUID and rect.bottom > row * TILE + 20:
                return LIQUID
            if char == SPIKES and rect.colliderect(column * TILE + 8, row * TILE + 22, TILE - 16, TILE - 22):
                found = SPIKES
        return found

    def spring_under(self, body):
        if body.vy <= 0:
            return None
        for column, row, char in self.tiles_around(body.rect.inflate(-10, 0)):
            if char == SPRING and row * TILE + 6 <= body.bottom <= row * TILE + 34:
                return column, row
        return None

    # --- Effects ---

    def burst(self, x, y, color, count=10):
        self.effects += [Particle(x, y, color) for _ in range(count)]

    def say(self, text, x, y, color=COLOR_WHITE):
        self.effects.append(FloatingText(text, x, y, color))

    def break_brick(self, column, row):
        self.grid[row][column] = '.'
        self.burst((column + 0.5) * TILE, (row + 0.5) * TILE, (170, 130, 110), 14)
        Sounds.play('break')

    def update(self, dt):
        self.time += dt
        for platform in self.platforms:
            platform.update(dt)
        for item in self.items:
            item.update(self, dt)
        for effect in self.effects:
            effect.update(dt)
        self.effects = [effect for effect in self.effects if effect.time > 0]
        for wave in self.waves:
            wave.update(self, dt)
        self.waves = [wave for wave in self.waves if not wave.is_gone]


class Background:
    """Layers that scroll more slowly when they are further away."""
    layers = {}

    @classmethod
    def load(cls, theme):
        if theme == 'forest':
            # Only the lower part of the images: the way through the forest, under the leaves
            size = SCREEN_HEIGHT / 500
            names = ('0011_0', '0010_1', '0009_2', '0008_3', '0007_Lights', '0006_4', '0005_5', '0004_Lights', '0003_6', '0002_7')
            speeds = (0, 0, 0.05, 0.12, 0.12, 0.2, 0.3, 0.3, 0.42, 0.42)
            layers = []
            for name, speed in zip(names, speeds):
                image = load_image(os.path.join(FOREST, 'PNG', 'Background layers', 'Layer_{}.png'.format(name)), size)
                layers.append((image.subsurface((0, image.get_height() - SCREEN_HEIGHT, image.get_width(), SCREEN_HEIGHT)), speed))
            return layers
        count = {'caves': 4, 'peaks': 4, 'castle': 3}[theme]
        speeds = {'caves': (0, 0.12, 0.25, 0.42), 'peaks': (0, 0.08, 0.18, 0.36), 'castle': (0, 0.06, 0.3)}[theme]
        return [(load_generated('{}/bg{}'.format(theme, i)), speeds[i]) for i in range(count)]

    @classmethod
    def draw(cls, surf, theme, camera_x):
        if theme not in cls.layers:
            # The layers moving together are merged, to have fewer images to draw
            merged = {}
            for image, speed in cls.load(theme):
                if speed in merged:
                    merged[speed].blit(image, (0, 0))
                else:
                    merged[speed] = image.copy()
            cls.layers[theme] = [(image.convert() if speed == 0 else image, speed) for speed, image in sorted(merged.items())]
        for image, speed in cls.layers[theme]:
            x = -round(camera_x * speed) % image.get_width()
            surf.blit(image, (x - image.get_width(), 0))
            if x < SCREEN_WIDTH:
                surf.blit(image, (x, 0))


class Level:
    """Plays one level. `result` becomes 'won' or 'lost' at the end."""

    def __init__(self, number, player):
        self.number = number
        self.player = player
        with open(os.path.join(LEVELS, LEVEL_FILES[number]), encoding='utf-8') as file:
            header, *rooms = file.read().split('===\n')
        settings = dict(line.split(': ', 1) for line in header.splitlines() if ': ' in line)
        self.name, self.theme = settings['name'], settings['theme']
        difficulty = float(settings['difficulty'])
        self.arena_waves = settings.get('waves', '').split()
        self.rooms = [Room(lines.splitlines(), self.theme, difficulty) for lines in rooms]
        self.room = self.rooms[0]
        self.checkpoint = self.room, self.room.start
        self.time = 0
        self.result = None
        self.kills = 0
        # The fight at the end of the level: None before, the number of the wave during, 'done' after
        self.arena = None
        self.boss = None
        self.score_before_arena = 0
        self.shake_time = 0
        self.portal_time = 0
        self.message, self.message_time = '', 0
        player.respawn(*self.room.start)
        player.animate(0)
        self.camera_x = self.wanted_camera_x()

    # --- Camera ---

    def wanted_camera_x(self):
        if isinstance(self.arena, int):
            return self.arena_left
        x = self.player.center_x - SCREEN_WIDTH / 2 + (40 if self.player.is_going_right else -40)
        return min(max(x, 0), self.room.width - SCREEN_WIDTH)

    @property
    def arena_left(self):
        return min(max(self.room.arena_x - SCREEN_WIDTH / 2, 0), self.room.width - SCREEN_WIDTH)

    def show(self, message, duration=2.0):
        self.message, self.message_time = message, duration

    # --- One frame ---

    def update(self, inputs, dt):
        player, room = self.player, self.room
        self.time += dt
        self.shake_time -= dt
        self.portal_time -= dt
        self.message_time -= dt
        room.update(dt)
        if player.update(inputs, room, dt):
            self.swing_sword()
        Sounds.set_running(player.is_running)
        if player.is_dead:
            if player.is_gone:
                self.lose_life()
        else:
            self.meet_tiles()
            self.collect()
            if inputs.down:
                self.enter_portal()
        self.update_monsters(dt)
        self.update_projectiles(dt)
        self.update_arena()
        self.camera_x += (self.wanted_camera_x() - self.camera_x) * min(9 * dt, 1)
        if (self.room.exit and not player.is_dead and self.arena in (None, 'done')
                and player.rect.colliderect(self.exit_rect) and self.result is None):
            self.result = 'won'

    @property
    def exit_rect(self):
        x, bottom = self.room.exit
        return pygame.Rect(round(x) - 20, bottom - 90, 40, 90)

    def lose_life(self):
        player = self.player
        player.lives -= 1
        if player.lives <= 0:
            self.result = 'lost'
            return
        self.room, position = self.checkpoint
        player.respawn(*position)
        for room in self.rooms:
            room.projectiles.clear()
        if isinstance(self.arena, int):
            # The fight starts again from the beginning
            self.arena = None
            self.boss = None
            player.score = self.score_before_arena
            self.rooms[0].monsters = [monster for monster in self.rooms[0].monsters if not monster.from_arena]
        self.camera_x = self.wanted_camera_x()

    # --- The player and the tiles ---

    def meet_tiles(self):
        player, room = self.player, self.room
        if player.bumped:
            self.bump(*player.bumped)
        spring = room.spring_under(player)
        if spring:
            player.bounce(SPRING_SPEED)
            room.spring_times[spring] = room.time
            Sounds.play('spring')
        danger = room.danger(player)
        if danger == LIQUID or player.y > ROWS * TILE + 40:
            color = {'forest': (120, 190, 210), 'caves': (180, 240, 110), 'peaks': (150, 200, 240), 'castle': (255, 170, 60)}
            if danger:
                room.burst(player.center_x, player.center_y, color[self.theme], 18)
            player.health = 0
            player.vx = 0
            Sounds.play('hurt')
        elif danger == SPIKES:
            player.take_hit(SPIKE_DAMAGE, player.center_x - player.vx)
        for position in room.checkpoints:
            if self.checkpoint != (room, position) and player.rect.collidepoint(position[0], position[1] - 20):
                self.checkpoint = room, position
                self.show('CHECKPOINT', 1.2)
                Sounds.play('checkpoint')

    def bump(self, column, row):
        room = self.room
        char = room.tile(column, row)
        x = (column + 0.5) * TILE
        # What stands on a bumped tile is hit too
        above = pygame.Rect(column * TILE, row * TILE - 20, TILE, 20)
        if char == 'B' or char in BLOCKS:
            for monster in room.monsters:
                if not monster.is_dead and monster.rect.colliderect(above):
                    self.hit_monster(monster, SWORD_DAMAGE, x)
        if char == 'B':
            room.break_brick(column, row)
        elif char in BLOCKS:
            room.grid[row][column] = 'U'
            # The bonus falls under the block, where the player is: above, it could be out of reach or in the ceiling
            item = Item(BLOCKS[char], x, (row + 1) * TILE + 30, pops=True)
            item.vx = item.vy = 0
            if item.kind == 'coin':
                self.gain(item)
            else:
                room.items.append(item)

    def collect(self):
        for item in self.room.items:
            if item.age > 0.25 and item.rect.colliderect(self.player.rect.inflate(10, 0)):
                self.gain(item)
                item.is_gone = True
        self.room.items = [item for item in self.room.items if not item.is_gone and item.y < ROWS * TILE + 100]

    def gain(self, item):
        player = self.player
        text, sound = '', item.kind
        if item.kind == 'coin':
            player.coins += 1
            player.score += COIN_SCORE
            text = '+{}'.format(COIN_SCORE)
            if player.coins % COINS_FOR_A_LIFE == 0:
                player.lives += 1
                text, sound = '1 UP', 'life'
        elif item.kind == 'potion':
            player.heal(POTION_HEALTH)
            text = '+{} HP'.format(POTION_HEALTH)
        elif item.kind == 'power':
            player.power_time = POWER_DURATION
            self.show('BLADE WAVES!', 1.5)
        elif item.kind == 'shield':
            player.has_shield = True
            self.show('SHIELD: IGNORES ONE HIT', 1.5)
            sound = 'power'
        elif item.kind == 'heart':
            player.lives += 1
            text, sound = '1 UP', 'life'
        if text:
            self.room.say(text, item.center_x, item.y - 10, COLOR_GOLD)
        Sounds.play(sound)

    def enter_portal(self):
        if self.portal_time > 0 or isinstance(self.arena, int):
            return
        for number, (x, bottom) in self.room.portals.items():
            if not self.player.rect.collidepoint(x, bottom - 30):
                continue
            for room in self.rooms:
                for other, position in room.portals.items():
                    if other == number and (room, position) != (self.room, (x, bottom)):
                        self.room = room
                        self.player.x, self.player.y = position[0] - self.player.width / 2, position[1] - self.player.height
                        self.player.vx = self.player.vy = 0
                        self.player.platform = None
                        self.portal_time = 0.6
                        self.camera_x = self.wanted_camera_x()
                        Sounds.play('portal')
                        return

    # --- Fights ---

    def swing_sword(self):
        player, room = self.player, self.room
        Sounds.play('sounds/sword.mp3')
        rect = player.sword_rect
        for monster in room.monsters:
            if not monster.is_dead and rect.colliderect(monster.rect):
                self.hit_monster(monster, SWORD_DAMAGE, player.center_x)
        for projectile in room.projectiles:
            if rect.colliderect(projectile.rect):
                projectile.explode()
        for column, row, char in list(room.tiles_around(rect)):
            if char == 'B':
                room.break_brick(column, row)
        if player.power_time > 0:
            side = 1 if player.is_going_right else -1
            room.waves.append(SwordWave(player.center_x + 40 * side, player.center_y, player.is_going_right))

    def hit_monster(self, monster, damage, from_x):
        was_calm = monster is self.boss and not monster.is_angry
        monster.take_hit(damage, from_x)
        if was_calm and monster.is_angry:
            # A little help for the second half of the fight
            self.room.items.append(Item('potion', monster.center_x, monster.y, pops=True))
        self.room.burst(monster.center_x, monster.center_y, (235, 235, 225), 5)
        if not monster.is_dead:
            return
        self.kills += 1
        self.player.score += monster.score
        self.room.say('+{}'.format(monster.score), monster.center_x, monster.y - 14)
        kind = 'potion' if random() < POTION_CHANCE else 'coin'
        self.room.items.append(Item(kind, monster.center_x, monster.center_y, pops=True))

    def update_monsters(self, dt):
        player, room = self.player, self.room
        for monster in room.monsters:
            # The monsters far away wait for the player
            if abs(monster.center_x - player.center_x) > 1.5 * SCREEN_WIDTH:
                continue
            room.projectiles += monster.update(player, room, dt)
            if isinstance(monster, SkeletonKing):
                self.obey(monster)
            if monster.is_dead:
                continue
            if room.danger(monster) and not monster.flies:
                monster.health = 0
                continue
            if player.is_dead or not player.rect.colliderect(monster.rect.inflate(-10, -8)):
                continue
            if player.vy > 120 and player.bottom < monster.y + 30:
                player.bounce(STOMP_SPEED)
                self.hit_monster(monster, SWORD_DAMAGE, player.center_x)
            else:
                player.take_hit(monster.contact_damage, monster.center_x)
        room.monsters = [monster for monster in room.monsters if not monster.is_gone]
        for wave in room.waves:
            for monster in room.monsters:
                if not monster.is_dead and monster not in wave.already_hit and wave.rect.colliderect(monster.rect):
                    wave.already_hit.append(monster)
                    self.hit_monster(monster, SWORD_DAMAGE, wave.x - wave.vx)

    def obey(self, boss):
        if boss.shakes:
            self.shake_time = 0.3
            Sounds.play('explosion')
        if boss.calls_help and sum(not monster.is_dead for monster in self.room.monsters) < 3:
            self.add_to_arena(choice('gem'), choice((90, SCREEN_WIDTH - 90)))

    def update_projectiles(self, dt):
        player, room = self.player, self.room
        for projectile in room.projectiles:
            was_exploding = projectile.is_exploding
            projectile.update(room, dt)
            if not projectile.is_exploding and not player.is_dead and projectile.rect.colliderect(player.rect):
                player.take_hit(projectile.damage, projectile.x - projectile.vx)
                projectile.explode()
            if projectile.is_exploding and not was_exploding and abs(projectile.x - player.center_x) < SCREEN_WIDTH:
                Sounds.play('hit')
        room.projectiles = [projectile for projectile in room.projectiles if not projectile.is_gone]

    # --- The arena at the end of the level ---

    def add_to_arena(self, char, x):
        is_flying = MONSTERS[char].flies
        monster = MONSTERS[char](self.arena_left + x, 160 if is_flying else 40, self.room.difficulty)
        monster.from_arena = True
        self.room.monsters.append(monster)
        self.room.burst(monster.center_x, monster.center_y, (190, 120, 240), 16)

    def update_arena(self):
        player, room = self.player, self.room
        if room.arena_x is None or player.is_dead or self.arena == 'done':
            return
        if self.arena is None:
            if player.center_x < room.arena_x - 60:
                return
            self.arena = 0
            self.score_before_arena = player.score
            if room.boss_position:
                self.boss = SkeletonKing(*room.boss_position)
                self.boss.from_arena = True
                room.monsters.append(self.boss)
                self.show(SkeletonKing.name, 2)
                Sounds.play('roar')
            else:
                self.start_wave()
        # Nobody leaves before the end
        left, right = self.arena_left, self.arena_left + SCREEN_WIDTH
        for body in [player] + [monster for monster in room.monsters if monster.from_arena]:
            body.x = min(max(body.x, left + 4), right - body.width - 4)
        if any(monster.from_arena and not monster.is_dead for monster in room.monsters) and not (self.boss and self.boss.is_dead):
            return
        if self.boss:
            for monster in room.monsters:
                monster.health = min(monster.health, 0)
            self.finish_arena('THE KING HAS FALLEN!')
        elif self.arena + 1 < len(self.arena_waves):
            self.arena += 1
            self.start_wave()
        else:
            self.finish_arena('THE WAY IS CLEAR!')

    def finish_arena(self, message):
        self.arena = 'done'
        self.room.projectiles.clear()
        self.show(message, 2.5)
        Sounds.play('checkpoint')

    def start_wave(self):
        monsters = self.arena_waves[self.arena]
        self.show('WAVE {} / {}'.format(self.arena + 1, len(self.arena_waves)), 1.6)
        # On both sides, away from the player
        spots = [60, SCREEN_WIDTH - 60, 150, SCREEN_WIDTH - 150]
        spots.sort(key=lambda spot: -abs(self.arena_left + spot - self.player.center_x))
        for i, char in enumerate(monsters):
            self.add_to_arena(char, spots[i % len(spots)])

    # --- Drawing ---

    def draw(self, surf):
        room = self.room
        camera_x = round(self.camera_x)
        if self.shake_time > 0:
            camera_x += round(6 * math.sin(self.shake_time * 90))
        Background.draw(surf, self.theme, camera_x)
        self.draw_landmarks(surf, camera_x)
        self.draw_tiles(surf, camera_x)
        for group in (room.items, room.monsters):
            for thing in group:
                if -400 < thing.x - camera_x < SCREEN_WIDTH + 200:
                    thing.draw(surf, camera_x)
        self.player.draw(surf, camera_x)
        for group in (room.waves, room.projectiles, room.effects):
            for thing in group:
                thing.draw(surf, camera_x)
        self.draw_hud(surf)

    def draw_landmarks(self, surf, camera_x):
        room, step = self.room, int(self.room.time * 8) % 4

        def place(image, position):
            surf.blit(image, image.get_rect(midbottom=(round(position[0] - camera_x), position[1] + LEVEL_TOP)))

        for position in room.checkpoints:
            place(load_generated('items/checkpoint{}'.format(int(self.checkpoint == (room, position)))), position)
        for position in room.portals.values():
            place(load_animation('items/portal', 4)[step], position)
            if self.player.rect.collidepoint(position[0], position[1] - 30):
                draw_text(surf, 'DOWN', DEFAULT_FONT_SIZE, center=(round(position[0] - camera_x), position[1] + LEVEL_TOP - 98))
        if room.exit:
            place(load_animation('items/exit', 4)[step], room.exit)

    def draw_tiles(self, surf, camera_x):
        room = self.room
        first = max(camera_x // TILE, 0)
        for column in range(first, min(first + SCREEN_WIDTH // TILE + 2, room.columns)):
            for row in range(ROWS):
                char = room.grid[row][column]
                if char != '.':
                    image = self.tile_image(char, column, row)
                    surf.blit(image, (column * TILE - camera_x, row * TILE + LEVEL_TOP))
        for platform in room.platforms:
            x, y = round(platform.x - camera_x), round(platform.y) + LEVEL_TOP
            if platform.is_crumbling:
                if platform.is_solid:
                    x += round(2 * math.sin(platform.time * 70))
                    surf.blit(load_generated('items/crumbling'), (x, y))
            else:
                image = load_generated(self.theme + '/platform')
                surf.blit(image, (x, y))
                surf.blit(image, (x + TILE, y))

    def tile_image(self, char, column, row):
        room, theme = self.room, self.theme
        if char == '#':
            is_top = row > 0 and room.tile(column, row - 1) != '#'
            return load_generated('{}/{}{}'.format(theme, 'top' if is_top else 'fill', (column * 7 + row * 3) % 3))
        if char == LIQUID:
            is_top = room.tile(column, row - 1) != LIQUID
            return load_generated('{}/{}{}'.format(theme, 'surface' if is_top else 'liquid', int(room.time * 4) % 4))
        if char == SPRING:
            is_pressed = room.time - room.spring_times.get((column, row), -1) < 0.15
            return load_generated('items/spring{}'.format(int(is_pressed)))
        if char in BLOCKS:
            return load_animation('items/block', 4)[int(room.time * 5) % 4]
        return load_generated({'=': theme + '/platform', 'B': theme + '/brick', SPIKES: theme + '/spikes', 'U': 'items/block_used'}[char])

    def draw_hud(self, surf):
        player = self.player
        draw_health_bar(surf, (20, 18), (190, 18), (0, 0, 0), (120, 20, 30), (70, 210, 90), player.health / PLAYER_MAX_HEALTH)
        surf.blit(load_generated('items/heart', 1.5), (20, 42))
        draw_text(surf, 'x{}'.format(player.lives), HUD_FONT_SIZE, topleft=(48, 42))
        surf.blit(load_generated('items/coin0', 1.5), (98, 42))
        draw_text(surf, 'x{}'.format(player.coins), HUD_FONT_SIZE, topleft=(126, 42))
        draw_text(surf, 'SCORE {}'.format(player.score), HUD_FONT_SIZE, topright=(SCREEN_WIDTH - 20, 16))
        draw_text(surf, 'TIME {}'.format(max(TIME_LIMIT - int(self.time), 0)), DEFAULT_FONT_SIZE, topright=(SCREEN_WIDTH - 20, 44))
        if self.boss and not self.boss.is_dead and self.arena != 'done':
            draw_text(surf, SkeletonKing.name, DEFAULT_FONT_SIZE, center=(SCREEN_WIDTH // 2, 84))
            draw_health_bar(surf, (SCREEN_WIDTH // 2 - 200, 98), (400, 14), (0, 0, 0), (60, 20, 30), (220, 50, 70),
                            self.boss.health / self.boss.max_health)
        if self.message_time > 0:
            draw_text(surf, self.message, 34, COLOR_GOLD, center=(SCREEN_WIDTH // 2, 170))
