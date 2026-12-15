#!/usr/bin/env python3
"""Opens 10 terminal windows at once, each animating the middle finger."""

import os
import shutil
import subprocess
import sys
import time

WINDOWS = 10

FINGER = r"""
                 ______
                |      |
                |      |
                |      |
                |      |
                |      |
                |      |
                |      |
           _____|      |_____
          |     |      |     |___
          |     |      |     |   |
          |     |      |     |   |
          |     |      |     |   |
        __|     |      |     |   |
       |  |                       |
       |  |                       |
       |  |                       |
       \                          /
        \                        /
         \                      /
          |                    |
          |                    |
          |____________________|
"""

MESSAGE = r"""
  _____ _   _  ____ _  __  _   _
 |  ___| | | |/ ___| |/ / | | | |
 | |_  | | | | |   | ' /  | | | |
 |  _| | |_| | |___| . \  | |_| |
 |_|    \___/ \____|_|\_\  \___/
"""


def animate(art: str, delay: float = 0.02) -> None:
    """Reveal the art one column at a time, left to right."""
    lines = art.strip("\n").split("\n")
    width = max(len(line) for line in lines)
    lines = [line.ljust(width) for line in lines]

    for col in range(width + 1):
        sys.stdout.write("\n".join(line[:col] for line in lines) + "\n")
        sys.stdout.flush()
        if col < width:
            sys.stdout.write(f"\033[{len(lines)}A")
        time.sleep(delay)


def child() -> None:
    """Runs inside each spawned window."""
    os.system("cls" if os.name == "nt" else "clear")
    animate(FINGER + MESSAGE)
    try:
        input("\n(press Enter to close)")
    except EOFError:
        pass


def self_command() -> list:
    """Command that re-runs this program in child mode."""
    if getattr(sys, "frozen", False):  # compiled with PyInstaller
        return [sys.executable, "--child"]
    return [sys.executable, os.path.abspath(__file__), "--child"]


def spawn_one(cmd: list) -> None:
    quoted = " ".join(f'"{c}"' for c in cmd)

    if sys.platform == "win32":
        subprocess.Popen(["cmd", "/c", "start", "", "cmd", "/k", quoted])
        return

    if sys.platform == "darwin":
        script = f'tell application "Terminal" to do script "{quoted}"'
        subprocess.Popen(["osascript", "-e", script])
        return

    # Linux: try common terminal emulators
    candidates = [
        ("x-terminal-emulator", ["-e"]),
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("xfce4-terminal", ["-x"]),
        ("kitty", []),
        ("alacritty", ["-e"]),
        ("xterm", ["-e"]),
    ]
    for name, flag in candidates:
        path = shutil.which(name)
        if path:
            subprocess.Popen([path] + flag + cmd)
            return
    sys.exit("No supported terminal emulator found.")


def main() -> None:
    cmd = self_command()
    for _ in range(WINDOWS):
        spawn_one(cmd)  # launched back-to-back so they all start together


if __name__ == "__main__":
    if "--child" in sys.argv:
        child()
    else:
        main()
