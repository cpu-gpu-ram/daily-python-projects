# Py-Shell

A shell written in Python where commands can be typed in plain English. You can type `list files` instead of `ls`, or `make folder` instead of `mkdir`. It started as a way to learn what each shell command does.

## Run

No extra packages needed.

```bash
python py_shell.py
```

Type `help` to see every command and `exit` to quit.

## Commands (v2.3)

| Category | Commands |
|---|---|
| Files | `ls`, `cd` (`cd home` goes to your home folder), `mkdir`, `rmdir`, `cp`, `mv`, `rm`, `tree` |
| Viewing | `peek` / `cat`, `file info`, `search` |
| System | `fff` (system info), `disk`, `who am i`, `time`, `clear` |
| Network | `ping` |
| Programs | `raw` / `bash`: run any real shell command |
| Archives | `zip`, `unzip` |
| Misc | `calc`, `log` / `history`, `!!` (repeat last command), `yes`, `help` |

Most commands work in one line (`cd projects`) or will ask you for the missing part (`cd`, then type the folder).

## Version history

The current version is `py_shell.py` (v2.3). Older versions are in `old-versions/`:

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
| v2.3 | `../py_shell.py` | `cd home`, `raw` command (replaces `lp` / `run`), safer `!!` and `calc` |

## Notes

- `rm`, `rmdir` and `raw` really change files on your computer. Be careful in folders you care about.
- v1.0 and v1.1 print a harmless `SyntaxWarning` about the banner on Python 3.12+. v2.0 fixed it with a raw string (`r"""..."""`).
