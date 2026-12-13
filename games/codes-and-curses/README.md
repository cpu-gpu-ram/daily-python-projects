# Codes & Curses

**Status: work in progress.**

A top-down game where the player picks between two classes, **Magic** and **Tech**, and survives a world with a day/night cycle. Enemies are more aggressive at night.

The plan is to build it in stages: get movement, collision and basic combat working and fun first, then add the bigger systems.

## Files

| File | What it does | State |
|---|---|---|
| `main.py` | Entry point. Opens a fullscreen window and runs the game loop | Stub: shows a black screen only |
| `constants.py` | Shared settings: window size, colours, player speed, tile size, day/night length | Done |
| `player.py` | Player movement (WASD / arrows), wall collision, health, damage | Working |
| `entities.py` | `Entity` base class and `BasicEnemy`, which wanders and chases the player when close | Working |
| `world.py` | Tile grid with a hard-coded test level, `is_solid()` collision check, drawing | Working |
| `ui.py` | Health bar | Working |
| `magic.py` | Mana stones, alchemy table, enchantments, the 5 elements | Not started |
| `tech.py` | Power towers, robots, tech tree, future tech armor | Not started |

All the files import each other by name (e.g. `from constants import TILE_SIZE`), so they have to stay in the same folder.

## Run

```bash
pip install -r requirements.txt
```

```bash
python main.py
```

Right now this only opens a black fullscreen window. Close it with Alt+F4 (Cmd+Q on macOS).

## Next steps

1. Wire `World`, `Player`, `BasicEnemy` and `draw_health_bar` into the loop in `main.py`.
2. Add the day/night timer using `DAY_LENGTH_SECONDS` and `NIGHT_LENGTH_SECONDS`.
3. Add a way for the player to attack.

## Known issues

- `player.py` defines `handle_input`, `update`, `_move_axis`, `_collides`, `take_damage` and `draw` twice in the `Player` class. Python keeps the second copy, so the class colour switching from the first copy (`_update_color`) never runs, and the player is always drawn in `PLAYER_COLOR`. Deleting the second copy fixes it.
- `magic.py` and `tech.py` refer to `docs/GAME_BIBLE.md`, which isn't in the repo yet.
