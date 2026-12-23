import math
import os
from random import uniform

import pygame

from assets import FANTASY, Sounds, flipped, load_generated, load_sheet, load_tiles
from physics import Body
from player import draw_health_bar
from static.csts import *


class Projectile:
    """Flies until it meets the player, a wall or the sword, then explodes."""
    ANIMATION_FPS = 14

    def __init__(self, sprites, flying_count, x, y, vx, vy=0, gravity=0, damage=PROJECTILE_DAMAGE, size=20):
        self.sprites, self.flying_count = sprites, flying_count
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.gravity = gravity
        self.damage = damage
        self.size = size
        self.time = 0
        self.is_exploding = False

    @property
    def rect(self):
        rect = pygame.Rect(0, 0, self.size, self.size)
        rect.center = round(self.x), round(self.y)
        return rect

    @property
    def index(self):
        index = int(self.time * self.ANIMATION_FPS)
        return self.flying_count + index if self.is_exploding else index % self.flying_count

    @property
    def is_gone(self):
        return self.index >= len(self.sprites) or not -100 < self.y < (ROWS + 2) * TILE

    def explode(self):
        if not self.is_exploding:
            self.is_exploding, self.time = True, 0

    def update(self, room, dt):
        self.time += dt
        if self.is_exploding:
            return
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if room.is_solid(math.floor(self.x / TILE), math.floor(self.y / TILE)):
            self.explode()

    def draw(self, surf, camera_x):
        if self.is_gone:
            return
        image = self.sprites[self.index]
        if self.vx < 0:
            image = pygame.transform.flip(image, True, False)
        surf.blit(image, image.get_rect(center=(round(self.x - camera_x), round(self.y) + LEVEL_TOP)))


class ShockWave(Projectile):
    """Runs along the ground: it has to be jumped over."""

    def __init__(self, x, bottom, vx):
        super().__init__([load_generated('items/shock')], 1, x, bottom - 26, vx, damage=BOSS_DAMAGE, size=36)

    def explode(self):
        self.y = 10000


class SwordWave:
    """Thrown by the player with the power-up. Goes through the monsters, and hits each of them once."""

    def __init__(self, x, y, is_going_right):
        image = load_generated('items/wave')
        self.image = image if is_going_right else pygame.transform.flip(image, True, False)
        self.x, self.y = x, y
        self.vx = WAVE_SPEED if is_going_right else -WAVE_SPEED
        self.time = 0
        self.already_hit = []

    @property
    def rect(self):
        return self.image.get_rect(center=(round(self.x), round(self.y)))

    @property
    def is_gone(self):
        return self.time > 1

    def update(self, room, dt):
        self.time += dt
        self.x += self.vx * dt
        if room.is_solid(math.floor(self.x / TILE), math.floor(self.y / TILE)):
            self.time = 10

    def draw(self, surf, camera_x):
        surf.blit(self.image, self.rect.move(-round(camera_x), LEVEL_TOP))


class Monster(Body):
    max_health = 100
    speed = 50
    # Size of the body, and where its feet are in the images
    size = 40, 60
    feet = 75, 101
    scale = MONSTER_SCALE
    # Distance from the player at which the monster stops walking
    stop_distance = 100
    sight = 430
    # Seconds between two throws
    throw_delay = 1.5
    attack_fps = ANIMATION_FPS
    # Images shown when the monster walks
    walking = (0,)
    score = 100
    flies = False
    contact_damage = CONTACT_DAMAGE
    # True for the monsters that come during the fight at the end of a level
    from_arena = False

    def __init__(self, x, bottom, difficulty=1.0):
        super().__init__(x, bottom, *self.size)
        self.difficulty = difficulty
        self.max_health = self.max_health * (1 + (difficulty - 1) / 2)
        self.health = self.max_health
        self.right_sprites = self.load_sprites()
        self.left_sprites = flipped(self.right_sprites)
        self.current_sprite = self.walking[0]
        self.is_going_right = False
        self.is_attacking = False
        self.is_awake = False
        self.animation_time = 0
        self.walked = 0
        self.cooldown = uniform(0.3, 1)
        self.stop_distance += uniform(-20, 20)
        self.stun_time = 0
        self.flash_time = 0
        self.death_time = 0

    def load_sprites(self):
        raise NotImplementedError

    def throw(self, player):
        """Returns the projectiles thrown at the end of the attack."""
        raise NotImplementedError

    @property
    def is_dead(self):
        return self.health <= 0

    @property
    def is_gone(self):
        return self.is_dead and self.death_time >= DEATH_DURATION or self.y > (ROWS + 2) * TILE

    @property
    def side(self):
        return 1 if self.is_going_right else -1

    def take_hit(self, damage, from_x):
        """Loses health, is pushed back and drops the throw it was preparing."""
        self.health -= damage
        self.is_awake = True
        self.stun_time = STUN_DURATION
        self.flash_time = HIT_FLASH_DURATION
        self.vx = KNOCKBACK_SPEED if from_x < self.center_x else -KNOCKBACK_SPEED
        self.is_attacking = False
        self.cooldown = max(self.cooldown, STUN_DURATION)
        Sounds.play('hit')

    def update(self, player, room, dt):
        """Returns the projectiles thrown during this frame."""
        self.flash_time -= dt
        self.animation_time += dt
        thrown = []
        if self.is_dead:
            self.death_time += dt
        if self.is_dead or self.stun_time > 0:
            # The push fades out while the monster is stunned
            self.stun_time -= dt
            self.vx -= self.vx * min(5 * dt, 1)
        else:
            self.cooldown -= dt
            distance = player.center_x - self.center_x
            is_near = abs(distance) < self.sight and abs(player.center_y - self.center_y) < 230
            sees = (is_near or self.from_arena) and not player.is_dead
            self.is_awake = sees or self.is_awake and abs(distance) < 2 * self.sight
            self.vx = 0
            if self.is_attacking:
                thrown = self.prepare_throw(player)
            elif self.is_awake:
                self.is_going_right = distance >= 0
                if abs(distance) > self.stop_distance:
                    self.walk(room)
                if self.cooldown <= 0 and sees:
                    self.is_attacking, self.animation_time = True, 0
            else:
                # Goes back and forth while nobody is around
                if not self.walk(room, 0.5) or self.hit_wall:
                    self.is_going_right = not self.is_going_right
        if not self.flies or self.is_dead:
            self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
        self.walked += abs(self.vx) * dt
        self.move(room, dt)
        if not self.is_attacking:
            self.current_sprite = self.walking[int(self.animation_time * 8) % len(self.walking)]
        return thrown

    def walk(self, room, factor=1.0):
        """Returns False when there is no floor to walk on."""
        if self.on_ground and not self.flies:
            ahead = self.center_x + self.side * (self.width / 2 + 6)
            column, row = math.floor(ahead / TILE), math.floor((self.bottom + 4) / TILE)
            if not (room.is_solid(column, row) or room.is_thin(column, row)) or room.is_dangerous(column, row - 1):
                return False
        self.vx = self.side * self.speed * self.difficulty * factor
        return True

    def prepare_throw(self, player):
        self.current_sprite = int(self.animation_time * self.attack_fps)
        if self.current_sprite < len(self.right_sprites):
            return []
        self.current_sprite = self.walking[0]
        self.is_attacking = False
        self.cooldown = self.throw_delay / self.difficulty
        return self.throw(player)

    def draw(self, surf, camera_x):
        image = (self.right_sprites if self.is_going_right else self.left_sprites)[self.current_sprite]
        if self.is_dead:
            image = image.copy()
            image.set_alpha(round(255 * max(1 - self.death_time / DEATH_DURATION, 0)))
        elif self.flash_time > 0:
            image = image.copy()
            image.fill((180, 180, 180, 0), special_flags=pygame.BLEND_RGBA_ADD)
        # There are no walking sprites, so walking is shown with small hops
        hop = 0 if self.flies else abs(math.sin(self.walked / 10)) * 5
        x, y = round(self.center_x - camera_x), round(self.bottom - hop) + LEVEL_TOP
        surf.blit(image, (x - round(self.feet[0] * self.scale), y - round(self.feet[1] * self.scale)))
        self.draw_health(surf, x, round(self.y) + LEVEL_TOP - 16)

    def draw_health(self, surf, x, y):
        if 0 < self.health < self.max_health:
            draw_health_bar(surf, (x - 18, y), (36, 7), (0, 0, 0), (255, 0, 0), (0, 255, 0), self.health / self.max_health)


class Goblin(Monster):
    """Quick and fragile, throws bombs from a distance."""
    max_health = 60
    speed = 80
    size = 40, 54
    stop_distance = 220
    throw_delay = 2

    def load_sprites(self):
        return load_tiles(os.path.join(FANTASY, 'Goblin', 'attack'), 12, self.scale)

    def throw(self, player):
        sprites = load_tiles(os.path.join(FANTASY, 'Goblin', 'projectile'), 19, self.scale)
        return [Projectile(sprites, 9, self.center_x + 35 * self.side, self.bottom - 32, PROJECTILE_SPEED * self.side)]


class Skeleton(Monster):
    """Slow and tough, comes close to the player."""
    max_health = 100
    speed = 45
    size = 44, 76
    stop_distance = 90
    throw_delay = 1.6
    # Slower than the other animations, so that the attack can be seen coming
    attack_fps = 12
    score = 150

    def load_sprites(self):
        return load_tiles(os.path.join(FANTASY, 'Skeleton', 'attack'), 6, self.scale)

    def sword(self, vx, vy=0, gravity=0):
        sprites = load_tiles(os.path.join(FANTASY, 'Skeleton', 'projectile'), 8, self.scale)
        return Projectile(sprites, 3, self.center_x + 35 * self.side, self.bottom - 32, vx, vy, gravity)

    def throw(self, player):
        return [self.sword(PROJECTILE_SPEED * self.side)]


class Mushroom(Monster):
    """Hardly moves, but fills the air above it with spores."""
    max_health = 70
    speed = 30
    size = 40, 56
    stop_distance = 60
    sight = 330
    throw_delay = 2.2
    attack_fps = 14
    walking = 0, 1, 2, 1
    score = 120

    def load_sprites(self):
        return load_sheet(os.path.join(FANTASY, 'Mushroom', 'Attack3.png'), self.scale)

    def throw(self, player):
        sprites = load_sheet(os.path.join(FANTASY, 'Mushroom', 'Projectile_sprite.png'), 2)
        return [Projectile(sprites, 4, self.center_x, self.y - 6, vx, -520, 1100) for vx in (-170, 0, 170)]


class FlyingEye(Monster):
    """Hovers above the player and aims at them."""
    max_health = 60
    speed = 95
    size = 44, 40
    feet = 80, 92
    stop_distance = 170
    throw_delay = 2.1
    attack_fps = 10
    walking = 3, 4, 5, 4
    score = 130
    flies = True

    def __init__(self, x, bottom, difficulty=1.0):
        super().__init__(x, bottom, difficulty)
        self.home_y = self.y

    def load_sprites(self):
        return load_sheet(os.path.join(FANTASY, 'Flying eye', 'Attack3.png'), self.scale)

    def update(self, player, room, dt):
        if not self.is_dead:
            target = player.y - 60 if self.is_awake else self.home_y
            target = max(target, 10) + 14 * math.sin(self.walked / 30 + self.animation_time * 3)
            self.vy = min(max((target - self.y) * 2, -120), 120)
        return super().update(player, room, dt)

    def throw(self, player):
        sprites = load_sheet(os.path.join(FANTASY, 'Flying eye', 'projectile_sprite.png'), 2)
        x, y = player.center_x - self.center_x, player.center_y - self.center_y
        length = max(math.hypot(x, y), 1)
        return [Projectile(sprites, 3, self.center_x, self.center_y, 250 * x / length, 250 * y / length)]


class SkeletonKing(Skeleton):
    """The boss. Gets faster and calls for help when it has lost half of its health."""
    name = 'THE SKELETON KING'
    max_health = 630
    speed = 75
    scale = 3.6
    size = 100, 180
    # Where the head is in each image, for the crown
    HEADS = (70, 49), (84, 50), (78, 52), (95, 57), (95, 57), (96, 57)
    score = 2000

    def __init__(self, x, bottom, difficulty=1.0):
        super().__init__(x, bottom)
        self.state, self.state_time = 'rest', 0.8
        # Too heavy for the thin platforms too
        self.drops = True
        self.turn = 0
        # What the room has to do for the boss: shake the screen, add a monster
        self.shakes, self.calls_help = False, False

    @property
    def is_angry(self):
        return self.health < self.max_health / 2

    def load_sprites(self):
        sprites = [image.copy() for image in super().load_sprites()]
        for image in sprites:
            image.fill((255, 170, 190), special_flags=pygame.BLEND_RGB_MULT)
        return sprites

    def take_hit(self, damage, from_x):
        # Too heavy to be pushed or interrupted
        self.health -= damage
        self.flash_time = HIT_FLASH_DURATION
        Sounds.play('hit' if self.health > 0 else 'roar')

    def start(self, state, duration):
        self.state, self.state_time, self.animation_time = state, duration, 0

    def update(self, player, room, dt):
        self.flash_time -= dt
        self.animation_time += dt
        self.state_time -= dt
        self.shakes, self.calls_help = False, False
        thrown = []
        if self.is_dead:
            self.death_time += dt / 3
            self.vx = 0
        else:
            thrown = getattr(self, 'do_' + self.state)(player)
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
        self.walked += abs(self.vx) * dt
        self.move(room, dt)
        return thrown

    def do_rest(self, player):
        self.vx = 0
        self.current_sprite = 0
        if self.state_time <= 0:
            self.is_going_right = player.center_x > self.center_x
            self.start('walk', 1.3)
        return []

    def do_walk(self, player):
        distance = player.center_x - self.center_x
        self.is_going_right = distance > 0
        self.vx = self.side * self.speed * (1.4 if self.is_angry else 1)
        self.current_sprite = (0, 1)[int(self.animation_time * 5) % 2]
        if self.state_time <= 0 or abs(distance) < 120:
            attacks = ['slash', 'leap', 'throw'] + (['call'] if self.is_angry else [])
            attack = attacks[self.turn % len(attacks)]
            self.turn += 1
            self.start(attack, 0.65 if self.is_angry else 0.85)
            if attack == 'leap':
                self.vy = -1050
                self.vx = min(max(distance / 0.8, -420), 420)
        return []

    def rest(self):
        self.start('rest', 0.7 if self.is_angry else 1.1)

    def do_slash(self, player):
        """Raises the sword, then sends a wave along the ground."""
        self.vx = 0
        self.current_sprite = 0 if self.state_time > 0.2 else 2
        if self.state_time > 0:
            return []
        self.current_sprite = 4
        self.rest()
        self.shakes = True
        sides = (1, -1) if self.is_angry else (self.side,)
        return [ShockWave(self.center_x + 50 * side, self.bottom, 330 * side) for side in sides]

    def do_leap(self, player):
        """Jumps on the player, and the landing sends waves on both sides."""
        self.current_sprite = 3
        if not self.on_ground or self.animation_time < 0.2:
            return []
        self.rest()
        self.shakes = True
        return [ShockWave(self.center_x + 50 * side, self.bottom, 300 * side) for side in (1, -1)]

    def do_throw(self, player):
        self.vx = 0
        self.current_sprite = 1 if self.state_time > 0.25 else 4
        if self.state_time > 0:
            return []
        self.rest()
        speeds = (-40, -330, -560) if not self.is_angry else (-40, -250, -430, -600)
        swords = [self.sword(PROJECTILE_SPEED * self.side, vy, 500 if vy < -100 else 0) for vy in speeds]
        return swords

    def do_call(self, player):
        self.vx = 0
        self.current_sprite = 2
        if self.state_time <= 0:
            self.calls_help = True
            Sounds.play('roar')
            self.rest()
        return []

    def draw_health(self, surf, x, y):
        if self.is_dead:
            return
        crown = load_generated('items/crown', 3)
        head_x, head_y = self.HEADS[self.current_sprite]
        offset = (head_x - self.feet[0]) * self.scale * self.side
        surf.blit(crown, crown.get_rect(midbottom=(round(x + offset), round(
            self.bottom + LEVEL_TOP - (self.feet[1] - head_y) * self.scale + 6))))


MONSTERS = {'g': Goblin, 's': Skeleton, 'm': Mushroom, 'e': FlyingEye, 'K': SkeletonKing}
