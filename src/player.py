import os
import pygame
from static.csts import *


# source: https://stackoverflow.com/questions/64867475/how-to-put-a-health-bar-over-the-sprite-in-pygame
def draw_health_bar(surf, pos, size, border_c, back_c, health_c, progress):
    pygame.draw.rect(surf, back_c, (*pos, *size))
    pygame.draw.rect(surf, border_c, (*pos, *size), 1)
    inner_pos = (pos[0] + 1, pos[1] + 1)
    inner_size = ((size[0] - 2) * progress, size[1] - 2)
    pygame.draw.rect(surf, health_c,
                     (round(inner_pos[0]), round(inner_pos[1]), round(inner_size[0]), round(inner_size[1])))


class Player(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.death_sprite = 0
        self.right_sprites, self.left_sprites, self.staticR_sprites, self.staticL_sprites, self.attackR_sprites, self.attackL_sprites, self.jumpR_sprites, self.jumpL_sprites, self.deathR_sprites, self.right_sprites, self.left_sprites, self.staticR_sprites, self.staticL_sprites, self.attackR_sprites, self.attackL_sprites, self.jumpR_sprites, self.jumpL_sprites, self.deathL_sprites = [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], [], []
        self.x = x
        self.y = y
        self.is_going_right = True
        self.is_attacking = False
        self.health = PLAYER_MAX_HEALTH
        self.generate_sprites()
        self.image = self.staticR_sprites[0]
        self.vertical_speed = 0
        self.attack_time = 0
        self.animation_time = 0
        self.jump_buffer = 0

    @property
    def is_jumping(self):
        return self.y < PLAYER_GROUND_Y

    @property
    def center_x(self):
        return self.x + self.image.get_width() / 2

    def reaches(self, enemy):
        distance = enemy.center_x - self.center_x
        return -15 <= (distance if self.is_going_right else -distance) <= SWORD_REACH

    def jump(self):
        self.jump_buffer = JUMP_BUFFER

    def attack(self):
        if not self.is_attacking:
            self.is_attacking = True
            self.attack_time = 0

    def move(self, direction, dt):
        """Moves sideways (-1 left, 0 still, 1 right) and returns how far the scenery has to scroll."""
        # The side is kept during an attack, so that the sword lands where it was aimed
        if direction and not self.is_attacking:
            self.is_going_right = direction > 0
        wanted_x = self.x + direction * PLAYER_SPEED * dt
        self.x = min(max(wanted_x, PLAYER_MIN_X), PLAYER_MAX_X)
        return -direction * SCROLL_SPEED * dt - (wanted_x - self.x)

    def fall(self, dt):
        if self.jump_buffer > 0 and not self.is_jumping:
            self.vertical_speed = -JUMP_SPEED
            self.jump_buffer = 0
        self.jump_buffer -= dt
        self.y += self.vertical_speed * dt + GRAVITY * dt * dt / 2
        self.vertical_speed += GRAVITY * dt
        if self.y >= PLAYER_GROUND_Y:
            self.land()

    def land(self):
        self.y = PLAYER_GROUND_Y
        self.vertical_speed = 0

    def swing(self, dt):
        """Returns True when the sword lands."""
        if not self.is_attacking:
            return False
        hit_time = SWORD_HIT_FRAME / ANIMATION_FPS
        lands = self.attack_time < hit_time <= self.attack_time + dt
        self.attack_time += dt
        if self.attack_time * ANIMATION_FPS >= len(self.attackR_sprites):
            self.is_attacking = False
        return lands

    def animate(self, direction, dt):
        self.animation_time += dt
        if self.is_attacking:
            sprites = self.attackR_sprites if self.is_going_right else self.attackL_sprites
            index = int(self.attack_time * ANIMATION_FPS)
        elif self.is_jumping:
            sprites = self.jumpR_sprites if self.is_going_right else self.jumpL_sprites
            index = int((self.vertical_speed + JUMP_SPEED) / (2 * JUMP_SPEED) * len(sprites))
        elif direction:
            sprites = self.right_sprites if self.is_going_right else self.left_sprites
            index = int(self.animation_time * ANIMATION_FPS) % len(sprites)
        else:
            sprites = self.staticR_sprites if self.is_going_right else self.staticL_sprites
            index = int(self.animation_time * IDLE_ANIMATION_FPS) % len(sprites)
        self.image = sprites[min(max(index, 0), len(sprites) - 1)]

    def draw_health(self, surf):
        health_rect = pygame.Rect(self.x + 145, self.y + 88, self.image.get_width() / 9, 10)
        draw_health_bar(surf, health_rect.topleft, health_rect.size,
                        (0, 0, 0), (255, 0, 0), (0, 255, 0), self.health / PLAYER_MAX_HEALTH)

    def dies(self):
        if self.is_going_right:
            self.image = self.deathR_sprites[self.death_sprite]
            self.death_sprite += 1
        else:
            self.image = self.deathL_sprites[self.death_sprite]
            self.death_sprite += 1

    def generate_sprites(self):
        num_walking_sprites = 8
        num_jumping_sprites = 6
        num_static_sprites = 10
        num_death_sprites = 7
        for i in range(num_walking_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites', 'run',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * PLAYER_SCALE, old_image.get_width() * PLAYER_SCALE))
            self.right_sprites.append(new_image)
            self.left_sprites.append(pygame.transform.flip(new_image, True, False))
        for i in range(num_jumping_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites', 'jump',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * PLAYER_SCALE, old_image.get_width() * PLAYER_SCALE))
            self.jumpR_sprites.append(new_image)
            self.jumpL_sprites.append(pygame.transform.flip(new_image, True, False))
        for i in range(num_walking_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites',
                             'attacker',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * PLAYER_SCALE, old_image.get_width() * PLAYER_SCALE))
            self.attackR_sprites.append(new_image)
            self.attackL_sprites.append(pygame.transform.flip(new_image, True, False))
        for i in range(num_static_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites', 'static',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * PLAYER_SCALE, old_image.get_width() * PLAYER_SCALE))
            self.staticR_sprites.append(new_image)
            self.staticL_sprites.append(pygame.transform.flip(new_image, True, False))
        for i in range(num_death_sprites):
            old_image = pygame.image.load(
                os.path.join('assets', 'Monster_Creatures_Fantasy(Version 1.3)', 'Fantasy Warrior', 'Sprites', 'death',
                             'tile00{}.png'.format(i)))
            new_image = pygame.transform.scale(old_image, (old_image.get_height() * PLAYER_SCALE, old_image.get_width() * PLAYER_SCALE))
            self.deathR_sprites.append(new_image)
            self.deathL_sprites.append(pygame.transform.flip(new_image, True, False))
