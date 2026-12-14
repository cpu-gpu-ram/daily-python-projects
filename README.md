# daily-python-projects

A collection of small Python projects: games, command-line tools and experiments. Each project lives in its own folder with its own README.

## Layout

```
games/
  asteroid-rush/       Neon arcade space shooter (pygame)
  blue-knight/         2D action platformer with a time-slowing boss (pygame)
  codes-and-curses/    Top-down magic-vs-tech game, work in progress (pygame)
tools/
  py-shell/            A beginner-friendly shell with plain-English commands
  sim-tracker/         Terminal app for tracking prepaid SIM cards and balances
  project-scaffolder/  Creates a new project folder with starter files
fun/
  fu10/                Prank: pops open 10 terminal windows with ASCII art
templates/
  pygame-window/       The smallest working pygame window, to copy from
```

## Projects

| Project | What it is | Needs |
|---|---|---|
| [Asteroid Rush](games/asteroid-rush) | Rotate, thrust and shoot through waves of asteroids, with power-ups and a saved high score | `pygame-ce` |
| [Blue Knight vs. Red Legion](games/blue-knight) | 10-level platformer: double jump, wall jump, dash, combo attacks and a "Sandevistan" boss | `pygame-ce` |
| [Codes & Curses](games/codes-and-curses) | Early-stage game: player movement, tile collision, a basic enemy and a health bar | `pygame-ce` |
| [Py-Shell](tools/py-shell) | Shell where you can type `list files` or `make folder` instead of remembering commands | standard library |
| [SIM Tracker](tools/sim-tracker) | Store SIMs, track top-ups and expiry, look up phone-number info, export to CSV | `phonenumbers` |
| [Project Scaffolder](tools/project-scaffolder) | Makes a folder with `main.py`, `README.md` and `requirements.txt` | standard library |
| [fu10](fun/fu10) | Opens 10 terminals at once, each animating a rude ASCII gesture | standard library |
| [Pygame Window](templates/pygame-window) | 8-line pygame starter | `pygame-ce` |

## Running a project

You need Python 3.10 or newer. From the repo root:

```bash
python -m venv .venv
```

```bash
source .venv/bin/activate        # Windows: .venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

Then `cd` into a project folder and run its main file, e.g.:

```bash
cd games/asteroid-rush && python asteroid_rush.py
```

The root `requirements.txt` installs everything every project needs. Each project folder with dependencies also has its own `requirements.txt`.

## Conventions

- One project per folder, inside the category that fits (`games`, `tools`, `fun`, `templates`).
- The newest version of a project sits at the top of its folder. Older versions go in `old-versions/` so the progression is still visible.
- File names use `snake_case` with no spaces, so they can be imported and typed easily.
