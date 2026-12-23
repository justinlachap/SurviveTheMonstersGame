from random import choice
from sys import exit
from time import sleep
import monster
from player import *
from static.csts import *

# Assets are loaded with paths relative to this folder
os.chdir(os.path.dirname(os.path.abspath(__file__)))

os.environ['SDL_VIDEO_WINDOW_POS'] = "%d,%d" % (SCREEN_POS, SCREEN_POS)
pygame.init()
background = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

player_1 = None
monsters = None
score = 0
surface = pygame.image.load(
    os.path.join('assets', 'Free Pixel Art Forest', 'Free Pixel Art Forest', 'Preview', 'Background.png'))
surface = pygame.transform.scale(surface, (surface.get_width() / 1.25, surface.get_height() / 1.25)).convert()
controls = pygame.image.load(
    os.path.join('assets', 'controls.png'))
controls = pygame.transform.scale(controls, (controls.get_width() / 2.5, controls.get_height() / 2.5))
background_x = 0
in_menu = True
pygame.font.init()
font = pygame.font.Font(pygame.font.match_font(DEFAULT_FONT_FAMILY), DEFAULT_FONT_SIZE)
title_font = pygame.font.Font(pygame.font.match_font(DEFAULT_FONT_FAMILY), TITLE_FONT_SIZE)
score_font = pygame.font.Font(pygame.font.match_font(DEFAULT_FONT_FAMILY), SCORE_FONT_SIZE)
text1, text2 = 'PLAY', 'CONTROLS'
color = COLOR_WHITE
play_button = font.render(text1, True, color)
controls_button = font.render(text2, True, color)
buttons = [pygame.Rect(220, 240, BUTTON_WIDTH, BUTTON_WIDTH / 2), pygame.Rect(370, 240, BUTTON_WIDTH, BUTTON_WIDTH / 2)]


def draw_scene():
    rel_x = round(background_x) % surface.get_width()
    background.blit(surface, (rel_x - surface.get_width(), 0))
    if rel_x < SCREEN_WIDTH:
        background.blit(surface, (rel_x, 0))


def draw_player():
    background.blit(player_1.image, (round(player_1.x), round(player_1.y)))


def get_direction():
    keys = pygame.key.get_pressed()
    if keys[pygame.K_DOWN] or keys[pygame.K_s]:
        return 0
    return (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])


def draw_menu():
    background.blit(surface, (0, 0))
    for j, e in enumerate([(play_button, (253, 255)), (controls_button, (390, 255))]):
        pygame.draw.ellipse(surface, COLOR_BTN_CTRL, buttons[j])
        background.blit(e[0], e[1])


# On devrait faire une classe pour garder les monsters au lieu de passer par réf.
def filter_monsters(_monsters, player):
    def is_hit(enemy):
        if player.is_going_right:
            return player.x + 71 <= enemy.x < player.x + 161
        return player.x - 90 < enemy.x <= player.x + 44

    return [enemy for enemy in _monsters if not is_hit(enemy)]


def draw_score():
    text = score_font.render('SCORE: {} / {}'.format(score, MONSTERS_TO_WIN), True, COLOR_WHITE)
    background.blit(text, (20, 20))


def show_end_screen(title):
    title_text = title_font.render(title, True, COLOR_WHITE)
    background.blit(title_text, title_text.get_rect(center=(SCREEN_WIDTH // 2, 230)))
    score_text = score_font.render('Monsters defeated: {} / {}'.format(score, MONSTERS_TO_WIN), True, COLOR_WHITE)
    background.blit(score_text, score_text.get_rect(center=(SCREEN_WIDTH // 2, 285)))
    pygame.display.update()
    sleep(END_SCREEN_DURATION)
    # Ignore what was pressed during the end screen, except closing the window
    pygame.event.clear([pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN])


def generate_new_monsters(_monsters, player):
    return _monsters + [choice([monster.Skeleton(player.x - 500), monster.Goblin(player.x - 500)])] if (
                len(_monsters) < 2) else _monsters


pygame.mixer.init()
pygame.mixer.music.load(os.path.join('assets', 'sounds', 'run.wav'))
sword_sound = pygame.mixer.Sound(os.path.join('assets', 'sounds', 'sword.mp3'))
music = False
clock = pygame.time.Clock()
while True:
    pygame.display.update()
    if in_menu:
        draw_menu()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
            if not event.type == pygame.MOUSEBUTTONDOWN:
                continue
            x, y = event.pos
            if not (buttons[0].collidepoint(x, y) or buttons[1].collidepoint(x, y)):
                continue
            in_menu = False
            player_1 = Player(400, 385)
            monsters = [monster.Skeleton(50), monster.Goblin(-300)]
            clock.tick()
            score = 0
            surface = pygame.image.load(
                os.path.join('assets', 'Free Pixel Art Forest', 'Free Pixel Art Forest', 'Preview',
                             'Background.png'))
            surface = pygame.transform.scale(surface, (surface.get_width() / 1.25, surface.get_height() / 1.25)).convert()
            if not buttons[1].collidepoint(x, y):
                continue
            background.blit(controls, (200, 400))
            pygame.display.update()
            sleep(1.5)
        continue
    dt = min(clock.tick(FPS) / 1000, MAX_FRAME_TIME)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                player_1.jump()
            elif event.key == pygame.K_SPACE:
                player_1.attack()

    direction = get_direction()
    scroll = player_1.move(direction, dt)
    background_x += scroll
    for monst in monsters:
        monst.scroll(scroll)
    player_1.fall(dt)
    if player_1.swing(dt):
        sword_sound.play()
        remaining_monsters = filter_monsters(monsters, player_1)
        score += len(monsters) - len(remaining_monsters)
        monsters = generate_new_monsters(remaining_monsters, player_1)
    player_1.animate(direction, dt)
    for monst in monsters:
        monst.update(player_1, dt)

    is_running = direction != 0 and not player_1.is_jumping
    if is_running and not music:
        pygame.mixer.music.play(-1)
    elif music and not is_running:
        pygame.mixer.music.stop()
    music = is_running

    draw_scene()
    draw_score()
    player_1.draw_health(background)
    draw_player()
    for monst in monsters:
        background.blit(monst.image, (round(monst.x), monst.y))
        if monst.has_projectile:
            background.blit(monst.projectile_image, (round(monst.projectile_x), monst.y + 30))

    # Checked once the frame is drawn, so that the last defeated monster is gone and the score is up to date
    if score < MONSTERS_TO_WIN and player_1.health > 0:
        continue
    pygame.mixer.music.stop()
    music = False
    if score >= MONSTERS_TO_WIN:
        show_end_screen('YOU WIN!')
    else:
        player_1.land()
        for i in range(7):
            sleep(0.2)
            player_1.dies()
            draw_scene()
            draw_player()
            pygame.display.update()
        show_end_screen('GAME OVER')
    in_menu = True
