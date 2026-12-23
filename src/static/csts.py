FPS: int = 60
MAX_FRAME_TIME: float = 0.05
ANIMATION_FPS: int = 20
IDLE_ANIMATION_FPS: int = 10
SCREEN_WIDTH: int = 742
SCREEN_HEIGHT: int = 634
BUTTON_WIDTH: int = 100
SCREEN_POS: int = 30
DEFAULT_FONT_FAMILY: str = 'arial'
DEFAULT_FONT_SIZE: int = 14
PLAYER_MAX_HEALTH: int = 100
MONSTER_SCALE: float = 1.5
PLAYER_SCALE: int = 2
MONSTERS_TO_WIN: int = 10
MONSTERS_AT_ONCE: int = 2

# Fights
PROJECTILE_DAMAGE: int = 15
SWORD_DAMAGE: int = 35
SWORD_REACH: int = 125
SWORD_HIT_FRAME: int = 4
KNOCKBACK_SPEED: int = 260
STUN_DURATION: float = 0.35
HIT_FLASH_DURATION: float = 0.1
DEATH_DURATION: float = 0.4

# Movement, in pixels per second
PLAYER_SPEED: int = 80
SCROLL_SPEED: int = 100
PROJECTILE_SPEED: int = 160
JUMP_SPEED: int = 650
GRAVITY: int = 2600
# A jump pressed this many seconds before landing still counts
JUMP_BUFFER: float = 0.12

# The player stays between these positions, then only the scenery scrolls
PLAYER_MIN_X: int = 120
PLAYER_MAX_X: int = 400
PLAYER_GROUND_Y: int = 385
TITLE_FONT_SIZE: int = 48
SCORE_FONT_SIZE: int = 24
END_SCREEN_DURATION: float = 2.5

# Colors
COLOR_WHITE: tuple = (255, 255, 255)
COLOR_BTN_CTRL: list = [49, 121, 176]
