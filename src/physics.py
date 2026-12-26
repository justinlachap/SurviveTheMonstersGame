"""Moves bodies through a room, with its walls, its thin platforms and its moving platforms."""
import math

import pygame

from static.csts import *


class Body:
    def __init__(self, center_x, bottom, width, height):
        self.width, self.height = width, height
        self.x, self.y = center_x - width / 2, bottom - height
        self.vx, self.vy = 0, 0
        self.on_ground = False
        self.hit_wall = False
        # The tile bumped by the head during the last move, as (column, row)
        self.bumped = None
        # The moving platform the body stands on
        self.platform = None
        # Whether the body goes down through the thin tiles
        self.drops = False

    @property
    def rect(self):
        return pygame.Rect(round(self.x), round(self.y), self.width, self.height)

    @property
    def center_x(self):
        return self.x + self.width / 2

    @property
    def center_y(self):
        return self.y + self.height / 2

    @property
    def bottom(self):
        return self.y + self.height

    def columns(self):
        return range(math.floor(self.x / TILE), math.floor((self.x + self.width - 0.01) / TILE) + 1)

    def rows(self):
        return range(math.floor(self.y / TILE), math.floor((self.bottom - 0.01) / TILE) + 1)

    def move(self, room, dt):
        if self.platform:
            self.move_sideways(room, self.platform.dx)
            self.y = self.platform.y - self.height
        self.hit_wall = self.move_sideways(room, self.vx * dt)
        self.move_vertically(room, self.vy * dt)

    def move_sideways(self, room, distance):
        self.x += distance
        if not distance:
            return False
        column = self.columns()[-1] if distance > 0 else self.columns()[0]
        if not any(room.is_solid(column, row) for row in self.rows()):
            return False
        self.x = column * TILE - self.width if distance > 0 else (column + 1) * TILE
        self.vx = 0
        return True

    def move_vertically(self, room, distance):
        old_bottom = self.bottom
        self.y += distance
        self.on_ground, self.bumped, self.platform = False, None, None
        if distance < 0:
            row = self.rows()[0]
            solid = [column for column in self.columns() if room.is_solid(column, row)]
            if solid:
                self.bumped = min(solid, key=lambda column: abs((column + 0.5) * TILE - self.center_x)), row
                self.y = (row + 1) * TILE
                self.vy = 0
            return
        for platform in room.platforms:
            is_above = old_bottom <= platform.y - min(platform.dy, 0) + 4
            if (platform.is_solid and is_above and self.bottom >= platform.y
                    and self.x < platform.x + platform.width and self.x + self.width > platform.x):
                self.land(platform.y)
                self.platform = platform
                platform.stepped_on()
                return
        row = self.rows()[-1]
        top = row * TILE
        for column in self.columns():
            is_floor = room.is_solid(column, row) or (
                room.is_thin(column, row) and old_bottom <= top + 1 and not self.drops)
            if is_floor:
                self.land(top)
                return

    def land(self, top):
        self.y = top - self.height
        self.vy = 0
        self.on_ground = True


class Platform:
    """A plank that comes and goes. Bodies only stand on it, they can jump through it from below."""
    is_crumbling = False
    is_solid = True

    def __init__(self, column, row, move_x=0, move_y=0):
        self.start_x, self.start_y = column * TILE, row * TILE
        self.x, self.y = self.start_x, self.start_y
        self.move_x, self.move_y = move_x, move_y
        self.width = 2 * TILE
        self.dx, self.dy = 0, 0
        self.time = 0

    def stepped_on(self):
        pass

    def update(self, dt):
        self.time += dt
        travel = (1 - math.cos(self.time * 1.3)) / 2
        x, y = self.start_x + self.move_x * travel, self.start_y + self.move_y * travel
        self.dx, self.dy = x - self.x, y - self.y
        self.x, self.y = x, y


class CrumblingPlatform(Platform):
    """Breaks shortly after somebody stands on it, and comes back later."""
    is_crumbling = True
    HOLDS, COMES_BACK = 0.45, 3

    def __init__(self, column, row):
        super().__init__(column, row)
        self.width = TILE
        self.is_stepped_on = False

    @property
    def is_solid(self):
        return self.time < self.HOLDS

    def stepped_on(self):
        self.is_stepped_on = True

    def update(self, dt):
        if self.is_stepped_on:
            self.time += dt
            if self.time >= self.COMES_BACK:
                self.time, self.is_stepped_on = 0, False
