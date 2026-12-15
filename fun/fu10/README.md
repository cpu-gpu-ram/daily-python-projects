# fu10

A prank script. It opens a bunch of terminal windows at the same time (10 by default), and each one animates an ASCII middle finger and a message, drawn left to right. Press Enter in a window to close it.

## Run

No extra packages needed.

```bash
python fu10.py                              # asks how many windows (Enter for 10)
python fu10.py 25                           # opens 25
python fu10.py 10 --message "happy birthday"  # your own text instead of the built-in one
python fu10.py 10 --delay 30                # goes off 30 seconds from now
python fu10.py 10 --no-scatter              # leave windows where the system puts them
```

You can open between 1 and 50 windows. Windows land in random spots on the screen (on Windows, macOS, xterm and GNOME Terminal; other terminals pick their own spot).

## Windows .exe

No Python needed. Download `fu10.exe` from the project's releases and double-click it; it asks how many windows. The .exe is built by the "Windows exe" GitHub Action: push a tag like `fu10-v1.2`, or run it from the Actions tab and pick fu10.

## How it works

The script starts copies of itself with a `--child` flag in new terminal windows:

- **Windows**: a new console window straight from Python, so paths with spaces work
- **macOS**: Terminal through `osascript`
- **Linux**: the first terminal it finds out of `x-terminal-emulator`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `kitty`, `alacritty`, `wezterm`, `foot` and `xterm`

If a window is too narrow for the art, it prints the art in one go instead of animating it, so nothing gets scrambled.

It still works after being packaged with PyInstaller (it checks `sys.frozen`). Build output (`*.exe`, `*.spec`, `build/`, `dist/`) is in `.gitignore`.

Only run it on your own computer, or on a friend's who's in on the joke.

## Versions

- **1.2**: your own message (`--message`), windows in random spots, a start delay (`--delay`), and a Windows .exe.
- **1.1**: pick how many windows; fixed Windows launches from folders with spaces, garbled animation on Windows, macOS quoting, and narrow windows. The previous version is in `old-versions/`.
- **1.0**: first version, always 10 windows.
