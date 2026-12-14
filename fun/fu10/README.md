# fu10

A prank script. It opens 10 terminal windows at the same time, and each one animates an ASCII middle finger and a message, drawn left to right. Press Enter in a window to close it.

## Run

No extra packages needed.

```bash
python fu10.py
```

Change `WINDOWS` at the top of the file to open a different number of windows.

## How it works

The script starts copies of itself with a `--child` flag in new terminal windows:

- **Windows**: `cmd /c start`
- **macOS**: Terminal through `osascript`
- **Linux**: the first terminal it finds out of `x-terminal-emulator`, `gnome-terminal`, `konsole`, `xfce4-terminal`, `kitty`, `alacritty` and `xterm`

It still works after being packaged with PyInstaller (it checks `sys.frozen`). Build output (`*.exe`, `*.spec`, `build/`, `dist/`) is in `.gitignore`.

Only run it on your own computer, or on a friend's who's in on the joke.
