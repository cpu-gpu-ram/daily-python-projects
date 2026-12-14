# Blue Knight vs. Red Legion: Sandevistan Edition

A 2D medieval action platformer. Fight through 10 levels of the Red Legion, from the castle courtyard down to the catacombs and up to the throne room, where a Berserker boss can slow time.

All the art and sound effects are generated in code. There are no asset files.

## Run

```bash
pip install -r requirements.txt
```

```bash
python blue_knight.py
```

## Controls

| Key | Action |
|---|---|
| ← / → or A / D | Move |
| ↑ / W / Space / Z | Jump. Press again in the air to double jump; press against a wall to wall jump |
| Shift / C | Dash (you can't be hit during a dash) |
| J / X / K | Slash. Land 3 hits in a row for a heavy finisher |
| P / Esc | Pause |
| M | Mute |
| R | Restart |
| F11 | Fullscreen |

On the title screen, press Enter to start, or 1-9 / 0 to jump to a level (0 is level 10).

## Levels

1. The Castle Courtyard
2. The Outer Ramparts
3. The High Battlements
4. Dungeon Gate
5. The Catacombs
6. The Bone Tunnels
7. The Abyssal Vault
8. The Marble Gallery
9. The Crimson Hall
10. The Royal Throne Room

## Folder contents

- `blue_knight.py`: the current version, with sound, pause and mute.
- `old-versions/blue_knight_no_sound.py`: the previous version, before sound and pause were added.
- `old-versions/gemini_draft_1.py` and `gemini_draft_2.py`: the first two prototypes of the idea, generated with Gemini. They're kept for reference and are much simpler than the current game.
