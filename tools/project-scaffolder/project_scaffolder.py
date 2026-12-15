#!/usr/bin/env python3
"""Project Scaffolder: makes a new project folder with starter files.

Version 1.1
- Templates: pygame game, CLI tool, or empty.
- Sets up a virtual environment (.venv) and installs requirements.
- Starts a git repo with a .gitignore.
- Name and options can be given on the command line instead of being asked.
"""

import argparse
import pathlib
import shutil
import subprocess
import sys
import time

VERSION = "1.1"

GITIGNORE = """\
__pycache__/
*.pyc
.venv/
venv/
build/
dist/
*.spec
.DS_Store
"""

TEMPLATES = {
    "empty": {
        "about": "main.py, README.md and requirements.txt, empty",
        "files": {
            "main.py": "",
            "requirements.txt": "",
        },
    },
    "cli": {
        "about": "a command-line tool with argument parsing",
        "files": {
            "main.py": '''\
#!/usr/bin/env python3
"""{name}: describe what it does here."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="{name}")
    parser.add_argument("target", nargs="?", default=".", help="what to work on")
    parser.add_argument("-v", "--verbose", action="store_true", help="print more detail")
    args = parser.parse_args()

    print(f"{name} running on {{args.target}}")


if __name__ == "__main__":
    main()
''',
            "requirements.txt": "",
        },
    },
    "pygame": {
        "about": "a pygame window with a game loop, ready to draw in",
        "files": {
            "main.py": '''\
"""{name}: a pygame game."""

import pygame

WIDTH, HEIGHT = 960, 540
FPS = 60


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("{name}")
    clock = pygame.time.Clock()

    player = pygame.Rect(WIDTH // 2 - 16, HEIGHT // 2 - 16, 32, 32)
    speed = 240  # pixels per second

    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        keys = pygame.key.get_pressed()
        player.x += (keys[pygame.K_d] - keys[pygame.K_a]) * speed * dt
        player.y += (keys[pygame.K_s] - keys[pygame.K_w]) * speed * dt
        player.clamp_ip(screen.get_rect())

        screen.fill((20, 24, 30))
        pygame.draw.rect(screen, (230, 230, 230), player)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
''',
            "requirements.txt": "pygame-ce\n",
        },
    },
}

README = """\
# {name}

{about}.

## Run

```bash
{activate}
python main.py
```
"""


def write_new(path: pathlib.Path, text: str) -> bool:
    """Write a file only if it doesn't exist yet. Never overwrites."""
    if path.exists():
        return False
    path.write_text(text, encoding="utf-8")
    return True


def make_venv(folder: pathlib.Path) -> None:
    venv = folder / ".venv"
    if venv.exists():
        print("  .venv already there, skipped")
        return
    print("  creating .venv ...")
    subprocess.run([sys.executable, "-m", "venv", str(venv)], check=True)
    reqs = (folder / "requirements.txt").read_text(encoding="utf-8").strip()
    if reqs:
        pip = venv / ("Scripts/pip.exe" if sys.platform == "win32" else "bin/pip")
        print("  installing requirements ...")
        result = subprocess.run([str(pip), "install", "-q", "-r", str(folder / "requirements.txt")])
        if result.returncode != 0:
            print("  couldn't install requirements (offline?). Run pip install -r requirements.txt later.")


def make_git(folder: pathlib.Path) -> None:
    if write_new(folder / ".gitignore", GITIGNORE):
        print("  wrote .gitignore")
    if (folder / ".git").exists():
        print("  already a git repo, skipped git init")
        return
    if not shutil.which("git"):
        print("  git isn't installed, skipped git init")
        return
    subprocess.run(["git", "init", "-q", str(folder)], check=True)
    print("  started a git repo")


def ask(question: str, default: str) -> str:
    try:
        answer = input(f"{question} [{default}]: ").strip()
    except (EOFError, KeyboardInterrupt):
        return default
    return answer or default


def ask_yes(question: str, default: bool) -> bool:
    answer = ask(question + " (y/n)", "y" if default else "n").lower()
    return answer.startswith("y")


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a new project folder with starter files.")
    parser.add_argument("name", nargs="?", help="folder name for the new project")
    parser.add_argument("-t", "--template", choices=TEMPLATES, help="pygame, cli or empty")
    parser.add_argument("--no-venv", action="store_true", help="don't create a virtual environment")
    parser.add_argument("--no-git", action="store_true", help="don't start a git repo")
    parser.add_argument("--version", action="version", version=f"Project Scaffolder {VERSION}")
    args = parser.parse_args()

    interactive = args.name is None
    name = args.name
    if interactive:
        try:
            name = input("Enter new project folder name: ").strip()
        except (EOFError, KeyboardInterrupt):
            name = ""
        if not name:
            print("Cancelled.")
            time.sleep(2)
            return

    template = args.template
    if template is None:
        if interactive:
            print("Templates:")
            for key, info in TEMPLATES.items():
                print(f"  {key:<7} {info['about']}")
            template = ask("Template", "empty")
            if template not in TEMPLATES:
                print(f"No template called {template!r}, using empty.")
                template = "empty"
        else:
            template = "empty"

    want_venv = not args.no_venv
    want_git = not args.no_git
    if interactive:
        want_venv = ask_yes("Create a virtual environment?", True)
        want_git = ask_yes("Start a git repo?", True)

    folder = pathlib.Path(name).resolve()
    project = folder.name
    info = TEMPLATES[template]
    activate = ".venv\\Scripts\\activate" if sys.platform == "win32" else "source .venv/bin/activate"

    try:
        folder.mkdir(parents=True, exist_ok=True)
        files = dict(info["files"])
        files["README.md"] = README.format(
            name=project,
            about=info["about"][0].upper() + info["about"][1:],
            activate=activate if want_venv else "# (no virtual environment)",
        )
        for filename, text in files.items():
            if write_new(folder / filename, text.format(name=project) if filename == "main.py" else text):
                print(f"  wrote {filename}")
            else:
                print(f"  {filename} already there, kept it")
        if want_git:
            make_git(folder)
        if want_venv:
            make_venv(folder)
        print(f"Done: {folder}")
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"Error creating project: {e}")

    if interactive:
        time.sleep(3)


if __name__ == "__main__":
    main()
