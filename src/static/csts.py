FPS: int = 60
MAX_FRAME_TIME: float = 0.05
ANIMATION_FPS: int = 20
IDLE_ANIMATION_FPS: int = 10
SCREEN_WIDTH: int = 742
SCREEN_HEIGHT: int = 634
SCREEN_POS: int = 30
BUTTON_WIDTH: int = 130
BUTTON_HEIGHT: int = 50
GAME_TITLE: str = 'Survive The Monsters'
DEFAULT_FONT_FAMILY: str = 'arial'
DEFAULT_FONT_SIZE: int = 16
HUD_FONT_SIZE: int = 20
TITLE_FONT_SIZE: int = 48
MONSTER_SCALE: float = 1.5
PLAYER_SCALE: int = 2

# Levels
TILE: int = 48
ROWS: int = 13
# The levels are a little less tall than the screen, so their first row starts lower
LEVEL_TOP: int = SCREEN_HEIGHT - ROWS * TILE

# Player
PLAYER_MAX_HEALTH: int = 100
START_LIVES: int = 3
COINS_FOR_A_LIFE: int = 50
INVINCIBLE_DURATION: float = 1.0
DEATH_ANIMATION_FPS: int = 5

# Movement, in pixels per second
PLAYER_SPEED: int = 220
ACCELERATION: int = 3200
ICE_ACCELERATION: int = 420
PROJECTILE_SPEED: int = 300
JUMP_SPEED: int = 960
SPRING_SPEED: int = 1260
STOMP_SPEED: int = 560
GRAVITY: int = 2600
MAX_FALL_SPEED: int = 850
# Releasing the jump early keeps this part of the speed, for small jumps
JUMP_CUT: float = 0.45
# A jump pressed this many seconds before landing, or after leaving a ledge, still counts
JUMP_BUFFER: float = 0.12
COYOTE_TIME: float = 0.09
# Time needed to go through a thin platform
DROP_DURATION: float = 0.1

# Fights
SWORD_DAMAGE: int = 35
SWORD_REACH: int = 120
SWORD_HIT_FRAME: int = 4
PROJECTILE_DAMAGE: int = 15
CONTACT_DAMAGE: int = 10
SPIKE_DAMAGE: int = 25
BOSS_DAMAGE: int = 15
KNOCKBACK_SPEED: int = 260
STUN_DURATION: float = 0.35
HIT_FLASH_DURATION: float = 0.1
DEATH_DURATION: float = 0.4

# Bonuses
POTION_HEALTH: int = 40
POWER_DURATION: float = 15
WAVE_SPEED: int = 480
POTION_CHANCE: float = 0.12

# Score
COIN_SCORE: int = 10
LEVEL_SCORE: int = 500
TIME_SCORE: int = 5
# No more time bonus after this many seconds in a level
TIME_LIMIT: int = 180

# Colors
COLOR_WHITE: tuple = (255, 255, 255)
COLOR_BLACK: tuple = (0, 0, 0)
COLOR_BTN_CTRL: tuple = (49, 121, 176)
COLOR_BTN_LOCKED: tuple = (70, 76, 92)
COLOR_GOLD: tuple = (255, 214, 90)
