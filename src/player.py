import os

import pygame

from assets import WARRIOR, Sounds, flipped, load_generated, load_tiles
from physics import Body
from static.csts import *

# Where the feet are in the images of the warrior
FEET_X, FEET_Y = 81 * PLAYER_SCALE, 101 * PLAYER_SCALE


# source: https://stackoverflow.com/questions/64867475/how-to-put-a-health-bar-over-the-sprite-in-pygame
def draw_health_bar(surf, pos, size, border_c, back_c, health_c, progress):
    pygame.draw.rect(surf, back_c, (*pos, *size))
    pygame.draw.rect(surf, border_c, (*pos, *size), 1)
    inner_pos = (pos[0] + 1, pos[1] + 1)
    inner_size = ((size[0] - 2) * max(progress, 0), size[1] - 2)
    pygame.draw.rect(surf, health_c,
                     (round(inner_pos[0]), round(inner_pos[1]), round(inner_size[0]), round(inner_size[1])))


class Inputs:
    """What the player asks for during one frame."""

    def __init__(self, direction=0, down=False, jump_held=False, jump=False, attack=False):
        self.direction = direction
        self.down = down
        self.jump_held = jump_held
        self.jump = jump
        self.attack = attack


class Player(Body):
    def __init__(self, x, bottom):
        super().__init__(x, bottom, 40, 80)
        self.sprites = {}
        for name, folder, count in (('run', 'run', 8), ('jump', 'jump', 6), ('attack', 'attacker', 8),
                                    ('idle', 'static', 10), ('death', 'death', 7)):
            right = load_tiles(os.path.join(WARRIOR, folder), count, PLAYER_SCALE)
            self.sprites[name] = right, flipped(right)
        self.lives = START_LIVES
        self.coins = 0
        self.score = 0
        self.has_shield = False
        self.power_time = 0
        self.is_going_right = True
        self.respawn(x, bottom)

    def respawn(self, x, bottom):
        self.x, self.y = x - self.width / 2, bottom - self.height
        self.vx, self.vy = 0, 0
        self.platform = None
        self.on_ground = True
        self.health = PLAYER_MAX_HEALTH
        self.is_attacking = False
        self.attack_time = 0
        self.animation_time = 0
        self.jump_buffer = 0
        self.drop_time = 0
        self.air_time = 0
        self.has_jumped = False
        self.invincible_time = INVINCIBLE_DURATION
        self.stun_time = 0
        self.death_time = 0

    @property
    def is_dead(self):
        return self.health <= 0

    @property
    def is_gone(self):
        return self.death_time * DEATH_ANIMATION_FPS >= len(self.sprites['death'][0]) + 1

    @property
    def is_running(self):
        return self.on_ground and abs(self.vx) > 40 and not self.is_dead

    def move_player(self, inputs, room, dt):
        """Only the movement, without the fights: the level tests rely on it too."""
        self.jump_buffer = JUMP_BUFFER if inputs.jump else self.jump_buffer - dt
        self.stun_time -= dt
        if self.stun_time <= 0:
            target = inputs.direction * PLAYER_SPEED
            step = (ICE_ACCELERATION if self.on_ground and room.is_icy(self) else ACCELERATION) * dt
            self.vx += min(max(target - self.vx, -step), step)
        self.air_time = 0 if self.on_ground else self.air_time + dt
        if self.on_ground:
            self.has_jumped = False
        if self.jump_buffer > 0 and not self.has_jumped and self.air_time <= COYOTE_TIME:
            self.vy = -JUMP_SPEED
            self.jump_buffer = 0
            self.has_jumped = True
            self.platform = None
            Sounds.play('jump')
        elif self.has_jumped and self.vy < -JUMP_SPEED * JUMP_CUT and self.air_time < 0.3 and not inputs.jump_held:
            self.vy = -JUMP_SPEED * JUMP_CUT
        self.drop_time -= dt
        if inputs.down and self.on_ground and not self.platform and room.has_floor_below(self):
            self.drop_time = DROP_DURATION
        self.drops = self.drop_time > 0
        self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
        self.move(room, dt)

    def bounce(self, speed):
        self.vy = -speed
        self.has_jumped = True
        # Too late for the jump to be cut when the key is not held
        self.air_time = 1
        self.platform = None

    def update(self, inputs, room, dt):
        """Returns True when the sword lands."""
        self.invincible_time -= dt
        self.power_time -= dt
        if self.is_dead:
            self.death_time += dt
            self.vx = 0
            self.vy = min(self.vy + GRAVITY * dt, MAX_FALL_SPEED)
            self.move(room, dt)
            self.animate(dt)
            return False
        # The side is kept during an attack, so that the sword lands where it was aimed
        if inputs.direction and not self.is_attacking:
            self.is_going_right = inputs.direction > 0
        if inputs.attack and not self.is_attacking:
            self.is_attacking, self.attack_time = True, 0
        self.move_player(inputs, room, dt)
        lands = self.swing(dt)
        self.animate(dt)
        return lands

    def swing(self, dt):
        if not self.is_attacking:
            return False
        hit_time = SWORD_HIT_FRAME / ANIMATION_FPS
        lands = self.attack_time < hit_time <= self.attack_time + dt
        self.attack_time += dt
        if self.attack_time * ANIMATION_FPS >= len(self.sprites['attack'][0]):
            self.is_attacking = False
        return lands

    @property
    def sword_rect(self):
        rect = pygame.Rect(0, 0, SWORD_REACH + 15, 120)
        rect.bottom = round(self.bottom)
        if self.is_going_right:
            rect.left = round(self.center_x) - 15
        else:
            rect.right = round(self.center_x) + 15
        return rect

    def take_hit(self, damage, from_x):
        """Returns False when the hit had no effect."""
        if self.invincible_time > 0 or self.is_dead:
            return False
        self.invincible_time = INVINCIBLE_DURATION
        if self.has_shield:
            self.has_shield = False
            Sounds.play('break')
            return False
        self.health -= damage
        # Not pushed in the air: a jump over a pit stays under control
        if self.on_ground:
            self.vx = 240 if from_x < self.center_x else -240
            self.vy = -260
            self.stun_time = 0.15
            self.platform = None
        Sounds.play('hurt')
        return True

    def heal(self, amount):
        self.health = min(self.health + amount, PLAYER_MAX_HEALTH)

    def animate(self, dt):
        self.animation_time += dt
        if self.is_dead:
            name, index = 'death', int(self.death_time * DEATH_ANIMATION_FPS)
        elif self.is_attacking:
            name, index = 'attack', int(self.attack_time * ANIMATION_FPS)
        elif not self.on_ground:
            name, index = 'jump', int((self.vy + JUMP_SPEED) / (2 * JUMP_SPEED) * 6)
        elif abs(self.vx) > 40:
            name, index = 'run', int(self.animation_time * ANIMATION_FPS) % 8
        else:
            name, index = 'idle', int(self.animation_time * IDLE_ANIMATION_FPS) % 10
        sprites = self.sprites[name][0 if self.is_going_right else 1]
        self.image = sprites[min(max(index, 0), len(sprites) - 1)]

    def draw(self, surf, camera_x):
        # Blinks while nothing can hurt the player
        if self.invincible_time > 0 and not self.is_dead and int(self.invincible_time * 14) % 2:
            return
        x, y = round(self.center_x - camera_x), round(self.bottom) + LEVEL_TOP
        surf.blit(self.image, (x - FEET_X, y - FEET_Y))
        if self.has_shield:
            pygame.draw.circle(surf, (150, 200, 255), (x, y - 42), 54, 2)
        if self.power_time > 0 and (self.power_time > 3 or int(self.power_time * 8) % 2):
            image = load_generated('items/power', 1)
            surf.blit(image, image.get_rect(center=(x, y - 104)))
