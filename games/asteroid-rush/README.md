# Asteroid Rush

A neon arcade space shooter. Fly a ship around a wrap-around screen, blast asteroids into smaller pieces, and survive waves that get bigger each round.

## Run

```bash
pip install -r requirements.txt
```

```bash
python asteroid_rush.py
```

## Controls

| Key | Action |
|---|---|
| A / D or ← / → | Rotate |
| W or ↑ | Thrust |
| Space | Shoot (hold to keep firing) |
| P | Pause |
| Esc | Quit |

## Power-ups

Shooting asteroids sometimes drops a power-up:

- **R**: rapid fire
- **T**: triple shot
- **S**: shield

## Notes

- Your best score is saved to `asteroid_rush_highscore.txt` next to the script. It's in `.gitignore`, so it won't get committed.
- Everything is drawn with shapes in code. There are no image or sound files.
