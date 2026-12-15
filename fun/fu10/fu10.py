#!/usr/bin/env python3
"""Opens a bunch of terminal windows at once, each animating the middle finger.

Version 1.2
- Your own message: `python fu10.py 10 --message "happy birthday"`.
- Windows land in random spots on the screen (turn off with --no-scatter).
- A delay: `--delay 30` sets it off 30 seconds after you run it.

Version 1.1
- Pick how many windows: `python fu10.py 25`, or type a number when asked.
- Windows: windows now open even when the file's path has spaces in it,
  and the animation draws cleanly instead of printing escape codes.
- macOS: fixed the Terminal launch breaking on quotes in the path.
- Narrow windows no longer scramble the animation.
"""

import argparse
import os
import random
import shlex
import shutil
import subprocess
import sys
import time

VERSION = "1.2"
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


def boxed(text: str) -> str:
    """Frame a custom message so it reads as a banner under the art."""
    text = text.strip()[:60]
    line = "+" + "-" * (len(text) + 2) + "+"
    return f"\n{line}\n| {text} |\n{line}\n"


def child(message: str = "") -> None:
    """Runs inside each spawned window."""
    os.system("cls" if os.name == "nt" else "clear")
    animate(FINGER + (boxed(message) if message else MESSAGE))
    try:
        input("\n(press Enter to close)")
    except (EOFError, KeyboardInterrupt):
        pass


def self_command(message: str = "") -> list:
    """Command that re-runs this program in child mode."""
    if getattr(sys, "frozen", False):  # compiled with PyInstaller
        cmd = [sys.executable, "--child"]
    else:
        cmd = [sys.executable, os.path.abspath(__file__), "--child"]
    if message:
        cmd += ["--message", message]
    return cmd


def random_spot() -> tuple:
    """A random top-left corner, kept clear of the screen's right and bottom edges."""
    return random.randint(0, 900), random.randint(0, 500)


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


def spawn_one(cmd: list, scatter: bool) -> None:
    x, y = random_spot()

    if sys.platform == "win32":
        # A new console straight from Python: no shell, so no quoting to break.
        startup = None
        if scatter:
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= 0x00000004  # STARTF_USEPOSITION
            startup.dwX, startup.dwY = x, y
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=startup)
        return

    if sys.platform == "darwin":
        shell_line = " ".join(shlex.quote(c) for c in cmd)
        applescript_line = shell_line.replace("\\", "\\\\").replace('"', '\\"')
        script = f'tell application "Terminal" to do script "{applescript_line}"'
        if scatter:
            script += f'\ntell application "Terminal" to set position of front window to {{{x}, {y}}}'
        subprocess.Popen(["osascript", "-e", script])
        return

    term = linux_terminal()
    if term is None:
        sys.exit("No supported terminal found. Install xterm, or any terminal listed in the README.")
    name = os.path.basename(term[0])
    if scatter and name in ("xterm", "x-terminal-emulator"):
        term = [term[0], "-geometry", f"+{x}+{y}"] + term[1:]
    elif scatter and name == "gnome-terminal":
        term = [term[0], f"--geometry=80x30+{x}+{y}"] + term[1:]
    # Other terminals pick their own spot; the windows still open.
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
    parser.add_argument("--message", default="", help="your own text instead of the built-in message")
    parser.add_argument("--delay", type=float, default=0, help="seconds to wait before the windows open")
    parser.add_argument("--no-scatter", action="store_true", help="don't move windows to random spots")
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"fu10 {VERSION}")
    args = parser.parse_args()

    if args.child:
        child(args.message)
        return

    count = args.count if args.count is not None else ask_count()
    if count < 1:
        sys.exit("Pick at least 1 window.")
    if count > MAX_WINDOWS:
        print(f"Capped at {MAX_WINDOWS} so your computer survives.")
        count = MAX_WINDOWS

    if args.delay > 0:
        print(f"Going off in {args.delay:g} seconds...")
        time.sleep(args.delay)

    cmd = self_command(args.message)
    for _ in range(count):
        spawn_one(cmd, scatter=not args.no_scatter)
        # A short gap stops some terminals (GNOME's especially) from merging
        # or dropping windows opened in the same instant.
        time.sleep(0.05)


if __name__ == "__main__":
    main()
