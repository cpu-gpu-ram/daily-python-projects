# Py-Shell

A shell written in Python where commands can be typed in plain English. You can type `list files` instead of `ls`, or `make folder` instead of `mkdir`. It started as a way to learn what each shell command does.

## Run

No extra packages needed on Linux and macOS. On Windows, `pip install pyreadline3` turns on tab completion and up-arrow history (it works without it, just without those two).

```bash
python py_shell.py
```

Type `help` to see every command and `exit` to quit.

**Windows .exe:** download `py-shell.exe` from the repo's releases; no Python needed. It's built by the "Windows exe" GitHub Action (tag `py-shell-v3.0`, or run it from the Actions tab).

## New in 3.0

- **Tab completion** for commands (including two-word ones like `make folder`) and for file and folder names.
- **Up-arrow history that survives restarts.** `history` lists past commands. Answers you type into prompts (y/n, numbers) are left out.
- **A recycle folder.** `rm` and `rmdir` ask first, then move things to `~/.py_shell/trash` instead of deleting them. `rmdir` now deletes full folders too.
- **Undo.** `undo` brings back the last deleted or moved thing. `trash` lists the recycle folder; `empty trash` clears it for good.
- **Your own commands.** `alias ll = ls`, `alias proj = cd projects`; `aliases` lists them, `unalias ll` removes one. They're saved between sessions.
- **No more crashes.** A command that fails (dividing by zero, peeking at a folder) prints what went wrong instead of closing the shell. Ctrl+C stops `yes` instead of killing everything, and `who am i` works in every terminal.

Everything Py-Shell saves lives in `~/.py_shell/`.

## Commands (v3.0)

| Category | Commands |
|---|---|
| Files | `ls`, `cd` (`cd home` goes to your home folder), `mkdir`, `rmdir`, `cp`, `mv`, `rm`, `tree`, `undo`, `trash`, `empty trash` |
| Viewing | `peek` / `cat`, `file info`, `search` |
| System | `fff` (system info), `disk`, `who am i`, `time`, `clear` |
| Network | `ping` |
| Programs | `raw` / `bash`: run any real shell command |
| Archives | `zip`, `unzip` |
| Misc | `calc`, `log` / `history`, `!!` (show last command), `yes`, `alias`, `unalias`, `aliases`, `help` |

Most commands work in one line (`cd projects`) or will ask you for the missing part (`cd`, then type the folder).

## Version history

The current version is `py_shell.py` (v3.0). Older versions are in `old-versions/`:

| Version | File | What changed |
|---|---|---|
| v0.1 | `py_shell_v0_1_prototype.py` | First prototype: basic file commands, list programs, system info |
| v0.2 | `py_shell_v0_2.py` | `who am i`, `where am i`, `clear`, file tree, disk usage, search, fake fastfetch |
| v0.3 | `py_shell_v0_3.py` | History, `peek`, date and time, file info; copying uses `shutil` |
| v1.0 | `py_shell_v1_0.py` | ASCII-art banner, `help` menu, `ping` |
| v1.1 | `py_shell_v1_1.py` | Renamed to Py-Shell |
| v2.0 | `py_shell_v2_0.py` | Greets you by username, `!!`, zip / unzip, run programs, calculator |
| v2.1 | `py_shell_v2_1.py` | Short command names (`ls`, `cd`, ...), comments throughout |
| v2.2 | `py_shell_v2_2.py` | One-line commands (`cd projects`) using `shlex` |
| v2.3 | `py_shell_v2_3.py` | `cd home`, `raw` command (replaces `lp` / `run`), safer `!!` and `calc` |
| v3.0 | `../py_shell.py` | Tab completion, lasting history, recycle folder with undo, confirm before deleting, aliases, crash fixes, Windows .exe |

## Notes

- `rm` and `rmdir` go to the recycle folder and can be undone. `raw` runs real shell commands and can't be undone, so be careful with it.
- v1.0 and v1.1 print a harmless `SyntaxWarning` about the banner on Python 3.12+. v2.0 fixed it with a raw string (`r"""..."""`).
