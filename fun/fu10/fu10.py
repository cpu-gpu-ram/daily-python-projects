#!/usr/bin/env python3
"""Opens a bunch of terminal windows at once, each animating the middle finger.

Version 1.1
- Pick how many windows: `python fu10.py 25`, or type a number when asked.
- Windows: windows now open even when the file's path has spaces in it,
  and the animation draws cleanly instead of printing escape codes.
- macOS: fixed the Terminal launch breaking on quotes in the path.
- Narrow windows no longer scramble the animation.
"""

import argparse
import os
import shlex
import shutil
import subprocess
import sys
import time

VERSION = "1.1"
DEFAULT_WINDOWS = 10
MAX_WINDOWS = 50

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


def enable_ansi() -> bool:
    """Turn on cursor-movement codes. Windows consoles need asking first."""
    if os.name != "nt":
        return sys.stdout.isatty()
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # stdout
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))  # VT processing
    except Exception:
        return False


def animate(art: str, delay: float = 0.02) -> None:
    """Reveal the art one column at a time, left to right."""
    lines = art.strip("\n").split("\n")
    width = max(len(line) for line in lines)
    lines = [line.ljust(width) for line in lines]

    cols = shutil.get_terminal_size((80, 24)).columns
    # If the window is too narrow the lines wrap, and moving the cursor back
    # up lands in the wrong place. Print it in one go instead.
    if not enable_ansi() or cols <= width:
        print("\n".join(line[: cols - 1] for line in lines))
        return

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
    except (EOFError, KeyboardInterrupt):
        pass


def self_command() -> list:
    """Command that re-runs this program in child mode."""
    if getattr(sys, "frozen", False):  # compiled with PyInstaller
        return [sys.executable, "--child"]
    return [sys.executable, os.path.abspath(__file__), "--child"]


def linux_terminal():
    """First terminal emulator found, with the flag it uses to run a command."""
    candidates = [
        ("x-terminal-emulator", ["-e"]),
        ("gnome-terminal", ["--"]),
        ("konsole", ["-e"]),
        ("xfce4-terminal", ["-x"]),
        ("kitty", []),
        ("alacritty", ["-e"]),
        ("wezterm", ["start", "--"]),
        ("foot", []),
        ("xterm", ["-e"]),
    ]
    for name, flag in candidates:
        path = shutil.which(name)
        if path:
            return [path] + flag
    return None


def spawn_one(cmd: list) -> None:
    if sys.platform == "win32":
        # A new console straight from Python: no shell, so no quoting to break.
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
        return

    if sys.platform == "darwin":
        shell_line = " ".join(shlex.quote(c) for c in cmd)
        applescript_line = shell_line.replace("\\", "\\\\").replace('"', '\\"')
        script = f'tell application "Terminal" to do script "{applescript_line}"'
        subprocess.Popen(["osascript", "-e", script])
        return

    term = linux_terminal()
    if term is None:
        sys.exit("No supported terminal found. Install xterm, or any terminal listed in the README.")
    subprocess.Popen(term + cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def ask_count() -> int:
    """Ask for a number when run by double-click, with no arguments."""
    try:
        raw = input(f"How many windows? (1-{MAX_WINDOWS}, Enter for {DEFAULT_WINDOWS}): ").strip()
    except (EOFError, KeyboardInterrupt):
        return DEFAULT_WINDOWS
    if not raw:
        return DEFAULT_WINDOWS
    if raw.isdigit():
        return int(raw)
    print(f"That's not a number, opening {DEFAULT_WINDOWS}.")
    return DEFAULT_WINDOWS


def main() -> None:
    parser = argparse.ArgumentParser(description="Open terminal windows that flip you off.")
    parser.add_argument("count", nargs="?", type=int, help=f"how many windows (1-{MAX_WINDOWS})")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"fu10 {VERSION}")
    args = parser.parse_args()

    if args.child:
        child()
        return

    count = args.count if args.count is not None else ask_count()
    if count < 1:
        sys.exit("Pick at least 1 window.")
    if count > MAX_WINDOWS:
        print(f"Capped at {MAX_WINDOWS} so your computer survives.")
        count = MAX_WINDOWS

    cmd = self_command()
    for _ in range(count):
        spawn_one(cmd)
        # A short gap stops some terminals (GNOME's especially) from merging
        # or dropping windows opened in the same instant.
        time.sleep(0.05)


if __name__ == "__main__":
    main()
