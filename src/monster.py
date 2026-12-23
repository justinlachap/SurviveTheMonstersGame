import os
import pygame
from static.csts import *


class Monster:
    def __init__(self, x):
        self.x = x
        self.health = MONSTER_MAX_HEALTH
        self.right_sprites = []
        self.left_sprites = []
        self.current_sprite = 0
        self.is_going_right = True
        self.wait = 0
        self.count = 0
        self.starts_attacking = 100
        self.has_projectile = False
        self.projectile_x = None
        self.projectile_is_going_right = None
        self.current_throw_sprite = 0
        self.animation_time = 0
        self.proj_sprites = []
        self.image, self.projectile_image = None, None

    def scroll(self, distance):
        self.x += distance
        if self.has_projectile:
            self.projectile_x += distance

    def update(self, player, dt):
        self.is_going_right = self.x <= player.x
        if self.has_projectile:
            self.move_projectile(player, dt)
        else:
            self.animation_time += dt
            while self.animation_time >= 1 / ANIMATION_FPS and not self.has_projectile:
                self.animation_time -= 1 / ANIMATION_FPS
                self.throw()
        self.image = (self.right_sprites if self.is_going_right else self.left_sprites)[self.current_sprite]

    def move_projectile(self, player, dt):
        if self.projectile_is_going_right:
            self.projectile_x += PROJECTILE_SPEED * dt
            is_past_player = self.projectile_x - 120 > player.x
        else:
            self.projectile_x -= PROJECTILE_SPEED * dt
            is_past_player = self.projectile_x - 40 < player.x
        if self.projectile_x >= player.x + 85 and self.x <= player.x + 95:
            self.has_projectile = False
            if not player.is_jumping:
                player.health -= PROJECTILE_DAMAGE
        elif is_past_player:
            self.has_projectile = False

    def throw(self):
        if self.current_sprite == len(self.left_sprites) - 1:
            self.has_projectile = True
            self.projectile_is_going_right = self.is_going_right
            self.projectile_x = self.x + 65 if self.is_going_right else self.x - 5
            self.current_sprite = 0
            self.animation_time = 0
        else:
            self.current_sprite += 1


class Goblin(Monster):
    def __init__(self, x):
        super().__init__(x)
        self.generate_sprites()
        self.image = self.right_sprites[self.current_sprite]
        self.y = 430
        self.count, starts_attacking = 0, 100
        self.projectile_image = self.proj_sprites[self.current_throw_sprite]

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
    def __init__(self, x):
        super().__init__(x)
        self.generate_sprites()
        self.image = self.right_sprites[self.current_sprite]
        self.y = 433
        self.projectile_image = self.proj_sprites[self.current_throw_sprite]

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
