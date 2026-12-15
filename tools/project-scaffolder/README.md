# Project Scaffolder

Makes a new project folder with starter files, a virtual environment and a git repo, ready to code in.

## Run

No extra packages needed.

```bash
python project_scaffolder.py                      # asks for everything
python project_scaffolder.py my-game -t pygame    # pygame game, venv and git
python project_scaffolder.py my-tool -t cli       # command-line tool
python project_scaffolder.py notes --no-venv --no-git
```

The folder is created relative to where you run the command from. Leave the name empty to cancel.

## Templates

| Template | What you get |
|---|---|
| `empty` | empty `main.py` and `requirements.txt` |
| `cli` | a `main.py` with argument parsing already set up |
| `pygame` | a pygame window with a game loop and a square you move with WASD; `requirements.txt` lists `pygame-ce` |

Every template also gets a `README.md` with run instructions, a `.gitignore`, a git repo (unless `--no-git`) and a `.venv` with the requirements installed (unless `--no-venv`).

Existing files are never overwritten: running it on a folder that already exists only adds what's missing.

## Versions

- **1.1**: templates, virtual environment, git repo with `.gitignore`, and command-line options. The previous version is in `old-versions/`.
- **1.0**: asks for a name and makes three empty files.
