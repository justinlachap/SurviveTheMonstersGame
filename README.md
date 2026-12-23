# SurviveTheMonstersGame

Get on an adventure with this 2D platformer by trying to survive different monsters, and getting to the end of the game!

Written in Python (@pygame).
Created with love by @justinlachap.

## How to play

```
pip install -r requirements.txt
python src/main.py
```

| Keys | Effect |
|---|---|
| Left / right, or A / D | Run |
| Up, or W | Jump (hold it to jump higher) |
| Down, or S | Enter a portal, go down through thin platforms |
| Space | Sword: hits monsters, breaks bricks, stops projectiles |
| P or Esc | Pause |
| M | Sound on / off |

Cross four worlds, each one harder than the last, and defeat the Skeleton King. At the end of a world, waves of monsters block the way out.
You can also jump on the monsters, bump the blocks from below, and look for the portals that lead to secret rooms.
50 coins give an extra life. The best score and the unlocked worlds are kept in `save.json`.

## Make your own levels

Each world is a text file in `src/levels`, with one character per tile. The meaning of each character is explained in the `Room` class of `src/world.py`.
A new file in this folder becomes a new world, in alphabetical order. The rooms after the first one, separated by `===`, are the secret rooms.

The tiles, items, backgrounds and sound effects in `src/assets/generated` are drawn by `tools/make_assets.py`.

Game is currently in development. Please come again soon for future releases.

## Credits

Forest background by Eder Muniz (Free Pixel Art Forest). Monsters from Monster Creatures Fantasy, and Fantasy Warrior (CC0).

last README mod.: 12/23/2026
