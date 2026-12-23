import math
import os
from random import uniform
import pygame
from player import draw_health_bar
from static.csts import *


class Monster:
    max_health = 100
    speed = 50
    # Distance from the player at which the monster stops walking
    stop_distance = 100
    # Seconds between two throws
    throw_delay = 1.5
    attack_fps = ANIMATION_FPS
    # The images of each kind of monster are only read once
    loaded_sprites = {}

    def __init__(self, x):
        self.x = x
        self.health = self.max_health
        self.current_sprite = 0
        self.is_going_right = True
        self.is_attacking = False
        self.has_projectile = False
        self.projectile_x = None
        self.projectile_is_going_right = None
        self.current_throw_sprite = 0
        self.animation_time = 0
        self.walked = 0
        self.cooldown = uniform(0.3, 1)
        self.stop_distance += uniform(-20, 20)
        self.stun_time = 0
        self.flash_time = 0
        self.knockback = 0
        self.death_time = 0
        if type(self) not in self.loaded_sprites:
            self.right_sprites, self.left_sprites, self.proj_sprites = [], [], []
            self.generate_sprites()
            # Per-pixel transparency is needed to make the monster flash without its background
            self.loaded_sprites[type(self)] = tuple(
                [image.convert_alpha() for image in sprites]
                for sprites in (self.right_sprites, self.left_sprites, self.proj_sprites))
        self.right_sprites, self.left_sprites, self.proj_sprites = self.loaded_sprites[type(self)]
        self.image = self.right_sprites[self.current_sprite]
        self.projectile_image = self.proj_sprites[self.current_throw_sprite]

    @property
    def center_x(self):
        return self.x + self.image.get_width() / 2

    @property
    def projectile_center_x(self):
        return self.projectile_x + self.projectile_image.get_width() / 2

    @property
    def is_dead(self):
        return self.health <= 0

    @property
    def is_gone(self):
        return self.is_dead and self.death_time >= DEATH_DURATION

    def scroll(self, distance):
        self.x += distance
        if self.has_projectile:
            self.projectile_x += distance

    def take_hit(self, from_left):
        """Loses health, is pushed back and drops the throw it was preparing."""
        self.health -= SWORD_DAMAGE
        self.stun_time = STUN_DURATION
        self.flash_time = HIT_FLASH_DURATION
        self.knockback = KNOCKBACK_SPEED if from_left else -KNOCKBACK_SPEED
        self.is_attacking = False
        self.current_sprite = 0
        self.cooldown = max(self.cooldown, STUN_DURATION)

    def update(self, player, dt):
        self.flash_time -= dt
        if self.has_projectile:
            self.move_projectile(player, dt)
        if self.is_dead or self.stun_time > 0:
            # The push fades out while the monster is stunned
            self.x += self.knockback * max(self.stun_time, 0) / STUN_DURATION * dt
            self.stun_time -= dt
            if self.is_dead:
                self.death_time += dt
            return
        self.cooldown -= dt
        distance = player.center_x - self.center_x
        if self.is_attacking:
            self.prepare_throw(dt)
        else:
            self.is_going_right = distance >= 0
            is_close = abs(distance) <= self.stop_distance
            if not is_close:
                step = self.speed * dt
                self.x += step if self.is_going_right else -step
                self.walked += step
            is_on_screen = 0 <= self.center_x <= SCREEN_WIDTH
            if self.cooldown <= 0 and is_on_screen and not self.has_projectile:
                self.is_attacking = True
                self.animation_time = 0
        self.image = (self.right_sprites if self.is_going_right else self.left_sprites)[self.current_sprite]

    def prepare_throw(self, dt):
        self.animation_time += dt
        self.current_sprite = int(self.animation_time * self.attack_fps)
        if self.current_sprite < len(self.right_sprites):
            return
        self.current_sprite = 0
        self.is_attacking = False
        self.cooldown = self.throw_delay
        self.has_projectile = True
        self.projectile_is_going_right = self.is_going_right
        self.projectile_x = self.center_x + (35 if self.is_going_right else -35) - self.projectile_image.get_width() / 2

    def move_projectile(self, player, dt):
        self.projectile_x += (PROJECTILE_SPEED if self.projectile_is_going_right else -PROJECTILE_SPEED) * dt
        # How far the projectile has gone past the player
        passed = self.projectile_center_x - player.center_x
        if not self.projectile_is_going_right:
            passed = -passed
        if 0 <= passed <= 35 and not player.is_jumping:
            self.has_projectile = False
            player.health -= PROJECTILE_DAMAGE
        elif passed > 35 and not -50 <= self.projectile_center_x <= SCREEN_WIDTH + 50:
            self.has_projectile = False

    def draw(self, surf):
        image = self.image
        if self.is_dead:
            image = image.copy()
            image.set_alpha(round(255 * max(1 - self.death_time / DEATH_DURATION, 0)))
        elif self.flash_time > 0:
            image = image.copy()
            image.fill((180, 180, 180, 0), special_flags=pygame.BLEND_RGBA_ADD)
        # There are no walking sprites, so walking is shown with small hops
        hop = abs(math.sin(self.walked / 10)) * 5
        surf.blit(image, (round(self.x), round(self.y - hop)))
        if self.has_projectile:
            surf.blit(self.projectile_image, (round(self.projectile_x), self.y + 30))
        if 0 < self.health < self.max_health:
            draw_health_bar(surf, (round(self.center_x) - 18, self.y + 55), (36, 7),
                            (0, 0, 0), (255, 0, 0), (0, 255, 0), self.health / self.max_health)


class Goblin(Monster):
    """Quick and fragile, throws bombs from a distance."""
    max_health = 60
    speed = 80
    stop_distance = 220
    throw_delay = 2
    y = 430

    def generate_sprites(self):
        num_attack_sprites, num_throw_sprites = 12, 19
        for i in range(num_attack_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)',
                             'Monster_Creatures_Fantasy(Version 1.3)', 'Goblin', 'attack',
                             ('tile00{}.png' if i <= 9 else 'tile0{}.png').format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * MONSTER_SCALE, old_image.get_width() * MONSTER_SCALE))
            self.right_sprites.append(new_image)
            self.left_sprites.append(pygame.transform.flip(new_image, True, False))

        for i in range(num_throw_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)',
                             'Monster_Creatures_Fantasy(Version 1.3)', 'Goblin', 'projectile',
                             ('tile00{}.png' if i <= 9 else 'tile0{}.png').format(i)))
            self.proj_sprites.append(
                pygame.transform.scale(old_image, (old_image.get_height() * MONSTER_SCALE, old_image.get_width() * MONSTER_SCALE)))


class Skeleton(Monster):
    """Slow and tough, comes close to the player."""
    max_health = 100
    speed = 45
    stop_distance = 90
    throw_delay = 1.6
    # Slower than the other animations, so that the attack can be seen coming
    attack_fps = 12
    y = 433

    def generate_sprites(self):
        num_attack_sprites, num_throw_sprites = 6, 8
        for i in range(num_attack_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)',
                             'Monster_Creatures_Fantasy(Version 1.3)', 'Skeleton', 'attack',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * MONSTER_SCALE, old_image.get_width() * MONSTER_SCALE))
            self.right_sprites.append(new_image)
            self.left_sprites.append(pygame.transform.flip(new_image, True, False))
        for i in range(num_throw_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)',
                             'Monster_Creatures_Fantasy(Version 1.3)', 'Skeleton', 'projectile',
                             'tile00{}.png'.format(i)))
            self.proj_sprites.append(
                pygame.transform.scale(old_image, (old_image.get_height() * MONSTER_SCALE, old_image.get_width() * MONSTER_SCALE)))
