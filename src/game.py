"""The menu, the pause and the screens between the levels."""
import pygame

import save
from assets import Sounds, draw_text
from player import Inputs, Player
from static.csts import *
from world import LEVEL_FILES, Background, Level

CONTROLS = (
    ('LEFT / RIGHT  or  A / D', 'Run'),
    ('UP  or  W', 'Jump (hold it to jump higher)'),
    ('DOWN  or  S', 'Enter a portal, go down through thin platforms'),
    ('SPACE', 'Sword: monsters, bricks, projectiles'),
    ('Jump on a monster', 'Hurts it and makes you bounce'),
    ('Bump a block from below', 'Finds what is hidden inside'),
    ('P  or  ESC', 'Pause'),
    ('M', 'Sound on / off'),
)
KEYS_LEFT, KEYS_RIGHT = (pygame.K_LEFT, pygame.K_a), (pygame.K_RIGHT, pygame.K_d)
KEYS_UP, KEYS_DOWN = (pygame.K_UP, pygame.K_w), (pygame.K_DOWN, pygame.K_s)


class Button:
    def __init__(self, text, center, action, width=BUTTON_WIDTH, is_enabled=True):
        self.text, self.action, self.is_enabled = text, action, is_enabled
        self.rect = pygame.Rect(0, 0, width, BUTTON_HEIGHT)
        self.rect.center = center

    def draw(self, surf):
        pygame.draw.ellipse(surf, COLOR_BTN_CTRL if self.is_enabled else COLOR_BTN_LOCKED, self.rect)
        draw_text(surf, self.text, DEFAULT_FONT_SIZE, center=self.rect.center)


class Game:
    def __init__(self):
        self.save = save.load()
        self.time = 0
        self.jump = self.attack = False
        self.is_new_record = False
        self.level = None
        self.player = None
        self.open_menu()

    # --- Changes of screen ---

    def open_menu(self):
        Sounds.set_running(False)
        self.state = 'menu'
        middle = SCREEN_WIDTH // 2
        self.buttons = [
            Button('PLAY', (middle - 80, 300), lambda: self.start(0)),
            Button('CONTROLS', (middle + 80, 300), self.open_controls),
        ]
        count = len(LEVEL_FILES)
        for i in range(count):
            is_unlocked = i < self.save['unlocked']
            self.buttons.append(Button(str(i + 1) if is_unlocked else '-', (middle + round((i - (count - 1) / 2) * 70), 410),
                                       lambda number=i: self.start(number), 50, is_unlocked))

    def open_controls(self):
        self.state = 'controls'
        self.buttons = [Button('BACK', (SCREEN_WIDTH // 2, 560), self.open_menu)]

    def start(self, number):
        self.player = Player(0, 0)
        self.is_new_record = False
        self.open_level(number)

    def open_level(self, number):
        self.level = Level(number, self.player)
        self.change_state('intro')

    def change_state(self, state):
        self.state, self.time, self.buttons = state, 0, []
        self.jump = self.attack = False
        Sounds.set_running(False)

    def pause(self):
        self.change_state('paused')
        middle = SCREEN_WIDTH // 2
        self.buttons = [Button('CONTINUE', (middle - 80, 340), lambda: self.change_state('playing')),
                        Button('MENU', (middle + 80, 340), self.end)]

    def end(self):
        self.store_score()
        self.open_menu()

    def store_score(self):
        if self.player.score > self.save['best_score']:
            self.save['best_score'] = self.player.score
            self.is_new_record = True
        save.store(self.save)

    def finish_level(self):
        level, player = self.level, self.player
        level.message_time = 0
        self.time_bonus = max(TIME_LIMIT - int(level.time), 0) * TIME_SCORE
        player.score += LEVEL_SCORE + self.time_bonus
        self.is_last = level.number + 1 == len(LEVEL_FILES)
        if not self.is_last:
            self.save['unlocked'] = max(self.save['unlocked'], level.number + 2)
        self.store_score()
        self.change_state('won')
        Sounds.play('win')

    # --- Events ---

    def handle(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            for button in self.buttons:
                if button.is_enabled and button.rect.collidepoint(event.pos):
                    button.action()
                    return
        if event.type == pygame.WINDOWFOCUSLOST and self.state == 'playing':
            self.pause()
        if event.type == pygame.KEYDOWN:
            self.press(event.key)

    def press(self, key):
        is_confirming = key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
        if key == pygame.K_m:
            Sounds.muted = not Sounds.muted
        elif self.state == 'playing':
            self.jump = self.jump or key in KEYS_UP
            self.attack = self.attack or key == pygame.K_SPACE
            if key in (pygame.K_p, pygame.K_ESCAPE):
                self.pause()
        elif self.state == 'paused' and (is_confirming or key in (pygame.K_p, pygame.K_ESCAPE)):
            self.change_state('playing')
        elif self.state == 'controls' and (is_confirming or key == pygame.K_ESCAPE):
            self.open_menu()
        elif self.state == 'menu' and is_confirming:
            self.start(0)
        elif self.state == 'intro' and is_confirming:
            self.change_state('playing')
        elif self.state in ('won', 'lost') and is_confirming and self.time > 0.6:
            self.leave_result()

    def leave_result(self):
        if self.state == 'won' and not self.is_last:
            self.open_level(self.level.number + 1)
        else:
            self.open_menu()

    def read_inputs(self, keys):
        def is_held(names):
            return any(keys[name] for name in names)
        inputs = Inputs(is_held(KEYS_RIGHT) - is_held(KEYS_LEFT), is_held(KEYS_DOWN), is_held(KEYS_UP), self.jump, self.attack)
        self.jump = self.attack = False
        return inputs

    # --- One frame ---

    def update(self, dt, keys):
        self.time += dt
        if self.state == 'intro' and self.time > 1.8:
            self.change_state('playing')
        elif self.state == 'playing':
            self.level.update(self.read_inputs(keys), dt)
            if self.level.result == 'won':
                self.finish_level()
            elif self.level.result == 'lost':
                self.store_score()
                self.change_state('lost')
                Sounds.play('lose')

    def draw(self, surf):
        if self.state in ('menu', 'controls'):
            self.draw_menu(surf)
        else:
            self.level.draw(surf)
            if self.state != 'playing':
                self.darken(surf)
                getattr(self, 'draw_' + self.state)(surf)
        for button in self.buttons:
            button.draw(surf)

    def darken(self, surf):
        veil = pygame.Surface(surf.get_size())
        veil.set_alpha(150)
        surf.blit(veil, (0, 0))

    def draw_lines(self, surf, title, *lines):
        middle = SCREEN_WIDTH // 2
        draw_text(surf, title, TITLE_FONT_SIZE, center=(middle, 200))
        for i, line in enumerate(lines):
            draw_text(surf, line, HUD_FONT_SIZE, center=(middle, 262 + 30 * i))

    def draw_menu(self, surf):
        middle = SCREEN_WIDTH // 2
        Background.draw(surf, 'forest', pygame.time.get_ticks() / 40)
        self.darken(surf)
        if self.state == 'controls':
            draw_text(surf, 'CONTROLS', TITLE_FONT_SIZE, center=(middle, 80))
            for i, (key, effect) in enumerate(CONTROLS):
                draw_text(surf, key, DEFAULT_FONT_SIZE, COLOR_GOLD, midright=(middle - 60, 160 + 44 * i))
                draw_text(surf, effect, DEFAULT_FONT_SIZE, midleft=(middle - 30, 160 + 44 * i))
            return
        draw_text(surf, GAME_TITLE, TITLE_FONT_SIZE, center=(middle, 150))
        draw_text(surf, 'BEST SCORE: {}'.format(self.save['best_score']), HUD_FONT_SIZE, COLOR_GOLD, center=(middle, 215))
        draw_text(surf, 'WORLDS', DEFAULT_FONT_SIZE, center=(middle, 366))

    def draw_intro(self, surf):
        self.draw_lines(surf, self.level.name, 'WORLD {} / {}'.format(self.level.number + 1, len(LEVEL_FILES)),
                        'LIVES x{}'.format(self.player.lives))

    def draw_paused(self, surf):
        self.draw_lines(surf, 'PAUSE')

    def result_lines(self):
        record = 'NEW RECORD!' if self.is_new_record else 'BEST SCORE: {}'.format(self.save['best_score'])
        return 'SCORE: {}'.format(self.player.score), record, '', 'Press ENTER'

    def draw_won(self, surf):
        title = 'YOU WIN!' if self.is_last else 'WORLD {} CLEAR!'.format(self.level.number + 1)
        self.draw_lines(surf, title, 'Monsters defeated: {}'.format(self.level.kills),
                        'Time bonus: {}'.format(self.time_bonus), *self.result_lines())

    def draw_lost(self, surf):
        self.draw_lines(surf, 'GAME OVER', *self.result_lines())
