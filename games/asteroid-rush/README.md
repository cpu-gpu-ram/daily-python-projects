# Asteroid Rush

A neon arcade space shooter. Fly a ship around a wrap-around screen, blast asteroids into smaller pieces, and survive waves that get bigger each round.

## Run

```bash
pip install -r requirements.txt
```

```bash
python asteroid_rush.py
```

**Windows .exe:** download `asteroid-rush.exe` from the repo's releases and double-click it; no Python needed. It's built by the "Windows exe" GitHub Action (tag `asteroid-rush-v1.1`, or run it from the Actions tab). Your high score is saved next to the .exe.

Asteroid Rush is the prototype that grew into [Neon Rift](https://github.com/cpu-gpu-ram/neon-rift).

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

## Versions

- **1.1**: Windows .exe; the high score is now saved next to the .exe instead of in a temporary folder that's wiped on exit. The previous version is in `old-versions/`.
- **1.0**: first version.
