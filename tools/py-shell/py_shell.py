#import all needed base packages.

import shlex
import sys
import os
import subprocess
import platform
import getpass
import pathlib
import shutil
import time
import datetime
import zipfile
import json

# readline gives tab completion and up-arrow history. It's built into Python on
# Linux and macOS; on Windows, `pip install pyreadline3` adds it.
try:
    import readline
except ImportError:
    readline = None

DATA_DIR = pathlib.Path.home() / ".py_shell"
HISTORY_FILE = DATA_DIR / "history"
ALIAS_FILE = DATA_DIR / "aliases.json"
TRASH_DIR = DATA_DIR / "trash"
DATA_DIR.mkdir(exist_ok=True)

#you like the assci art i used a text to art converter.
print(r"""
  ____             ____  _          _ _
 |  _ \ _   _     / ___|| |__   ___| | |
 | |_) | | | |____\___ \| '_ \ / _ \ | |
 |  __/| |_| |_____|__) | | | |  __/ | |
 |_|    \__, |    |____/|_| |_|\___|_|_|
        |____|
V3.0

""")
#greets the user
programs_list = []
print(f"Welcome to Py-Shell! , {getpass.getuser()}" \
"\nThis program will translate your commands into shell/bash." \
    "\nType 'exit' to quit the program.")

#list all files in the directory
def ls():
    files = os.listdir('.')
    for file in files:
        print(file)

#changes the directory (needs to be updated) for one line cmd with out losing compatablity for thee old way

def cd(path=None):
    if path is None:
        path = input('What directory/path ?')
    if path == 'home':
        path = os.path.expanduser('~')
    try:
        os.chdir(path)
        print(f"Changed directory to {path}")
    except FileNotFoundError:
        print(f"Directory {path} not found.")
#makes new directory needs to be updated for one line cmd

def mkdir(path =None):
    if path is None:
        path = input("What's the name ?")
    try:
        os.mkdir(path)
        print(f"Directory {path} created.")
    except FileExistsError:
        print(f"Directory {path} already exists.")

#safety net: deleted things go to a recycle folder, and every delete or move can be undone

undo_stack = []


def confirm(question):
    answer = input(f"{question} (y/n) ").strip().lower()
    return answer.startswith('y')


def to_trash(path):
    """Move a file or folder into the recycle folder instead of deleting it."""
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    slot = TRASH_DIR / stamp
    slot.mkdir(parents=True)
    original = pathlib.Path(path).resolve()
    shutil.move(str(original), str(slot / original.name))
    undo_stack.append(('delete', str(original), str(slot / original.name)))


def undo():
    if not undo_stack:
        print('Nothing to undo.')
        return
    action, original, now = undo_stack.pop()
    if os.path.exists(original):
        print(f"Can't undo: something is already at {original}.")
        undo_stack.append((action, original, now))
        return
    shutil.move(now, original)
    if action == 'delete':
        print(f"Restored {original}.")
    else:
        print(f"Moved {now} back to {original}.")


def trash():
    items = sorted(TRASH_DIR.glob('*/*')) if TRASH_DIR.exists() else []
    if not items:
        print('The recycle folder is empty.')
        return
    for item in items:
        print(f"{item.parent.name}  {item.name}")
    print(f"{len(items)} item(s) in {TRASH_DIR}")


def empty_trash():
    if not TRASH_DIR.exists() or not any(TRASH_DIR.iterdir()):
        print('The recycle folder is already empty.')
        return
    if confirm('Delete everything in the recycle folder for good?'):
        shutil.rmtree(TRASH_DIR)
        TRASH_DIR.mkdir()
        undo_stack[:] = [u for u in undo_stack if u[0] != 'delete']
        print('Recycle folder emptied.')

#deletes a folder (full or empty) into the recycle folder, after asking

def rmdir(path =None):
    if path is None:
        path = input("What's the name ?")
    if not os.path.isdir(path):
        print(f"Directory {path} not found.")
        return
    count = sum(len(files) for _, _, files in os.walk(path))
    if not confirm(f"Delete folder {path} ({count} file(s) inside)?"):
        print('Cancelled.')
        return
    to_trash(path)
    print(f"Directory {path} moved to the recycle folder. Type 'undo' to bring it back.")

#copies file need to update for one cmd to copy

def cp(src =None, dst =None):
    if src is None:
        src = input("What's the name ?")
        dst = input("What the desintation ? (path/folder name)")
    try:
        shutil.copy(src, dst)
        print(f"File {src} copied to {dst}.")
    except shutil.Error:
        print(f"Failed to copy {src} to {dst}.")

#moves file need to update for one cmd to copy

def mv(src =None, dst =None):
    if src is None:
        src = input("What's the name ?")
        dst = input("What the desintation ? (path/folder name)")

    try:
        final = shutil.move(src, dst)
        undo_stack.append(('move', str(pathlib.Path(src).resolve()), str(pathlib.Path(final).resolve())))
        print(f"File {src} moved to {dst}.")
    except (shutil.Error, FileNotFoundError):
        print(f"Failed to move {src} to {dst}.")

#removes file need to update for one cmd to copy

def rm(path =None):
    if path is None:
        path = input("What's the name ?")

    if not os.path.isfile(path):
        print(f"File {path} not found.")
        return
    if not confirm(f"Delete {path}?"):
        print('Cancelled.')
        return
    to_trash(path)
    print(f"File {path} moved to the recycle folder. Type 'undo' to bring it back.")

#repeats the users input until crash

def yes():
    usr_input = input("What should I repeat? (Ctrl+C stops it) ")
    try:
        while True:
            print(usr_input)
    except KeyboardInterrupt:
        print("\nStopped.")


#outputs uername

def who_am_i():
    print(f"User: {getpass.getuser()}")

#clears terminal

def clr():
    if sys.platform.startswith('win'):
        os.system('cls')
    else:
        os.system('clear')

#outputs current user directorys file tree

def file_tree():
    for root, dirs, files in os.walk('.'):
        level = root.replace(os.getcwd(), '').count(os.sep)
        indent = ' ' * 4 * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 4 * (level + 1)
        for file in files:
            print(f"{subindent}{file}")

#Shows disk space

def disk():
   if shutil.disk_usage('.'):
        total, used, free = shutil.disk_usage('.')
        print(f"Total: {total // (2**30)} GB")
        print(f"Used: {used // (2**30)} GB")
        print(f"Free: {free // (2**30)} GB")

#search current directory for keyword

def search(keyword =None):
    if keyword is None:
        keyword = input("What we looking for boss ? ")

    found = False
    for root, dirs, files in os.walk('.'):
        for file in files:
            if keyword.lower() in file.lower():
                print(os.path.join(root, file))
                found = True
    if not found:
        print(f"No files found matching '{keyword}'.")

#fetchs system info

def fff():
    print("Fetching data...")
    time.sleep(2)
    print("Data fetched successfully!")
    print(platform.platform())
    print(f"Python version: {platform.python_version()}")
    print(f"User: {getpass.getuser()}")
    print(f"Current working directory: {os.getcwd()}")
    print(f"System architecture: {platform.architecture()[0]}")
    print(f"Processor: {platform.processor()}")
    print(f"Machine: {platform.machine()}")
    print(f"Node: {platform.node()}")
    print(f"System: {platform.system()}")
    print(f"Release: {platform.release()}")
    print(f"Version: {platform.version()}")
    print(';)')

#command history

def log():
    if not history:
        print('No history yet.')
    for number, line in enumerate(history[-50:], start=max(1, len(history) - 49)):
        print(f"{number:>4}  {line}")

#reads out files

def peek(file_name =None):
    if file_name is None:
        file_name = input("What's the name ?")

    try:
        print(open(file_name).read())
    except FileNotFoundError:
        print(f"File {file_name} not found.")

#get system date and time


def date():
    now = datetime.datetime.now()
    print(f"Current date and time: {now}")

#Shows basic info about a file

def file_info(file_name =None):
    if file_name is None:
        file_name = input("What's the name ?")

    try:
        file_path = pathlib.Path(file_name)
        print(f"File name: {file_path.name}")
        sizeinbytes = file_path.stat().st_size
        if sizeinbytes < 2**10:
            print(f"File size: {sizeinbytes} bytes")
        elif sizeinbytes < 2**20:
            print(f"File size: {sizeinbytes // 2**10} KB")
        elif sizeinbytes < 2**30:
            print(f"File size: {sizeinbytes // 2**20} MB")
        else:
            print(f"File size: {sizeinbytes // 2**30} GB")
        print(f"File created: {datetime.datetime.fromtimestamp(file_path.stat().st_ctime)}")
        print(f"File modified: {datetime.datetime.fromtimestamp(file_path.stat().st_mtime)}")
    except FileNotFoundError:
        print(f"File {file_name} not found.")

#Should print all commands

def help():
    print("""
    ============ PY-SHELL COMMANDS ============

    FILE MANAGEMENT
    ls / list files / files       - list files in current directory
    cd / change directory         - change directory
    mkdir / make folder           - create new directory
    cp / copy                     - copy a file
    mv / move / rename            - move or rename a file
    rm / remove / destroy         - delete a file (asks first, goes to recycle folder)
    rmdir / remove folder         - delete a folder (asks first, goes to recycle folder)
    undo                          - undo the last delete or move
    trash / recycle               - list what's in the recycle folder
    empty trash                   - delete the recycle folder's contents for good
    tree / file tree              - show directory tree

    FILE VIEWING
    peek / cat                    - read a text file
    file info                     - show file size and dates
    search                        - search for files by name

    SYSTEM
    fff / fakefastfetch           - show system info
    disk / space                  - show disk usage
    who am i / identity           - show current user
    time                          - show current date and time
    clr / clear                   - clear the screen

    NETWORK
    ping / connect                - ping an ip or domain

    PROGRAMS
    raw / bash / shell / terminal - run any bash command directly

    ARCHIVE
    zip / archive                 - zip a folder
    unzip / unarchive             - extract a zip file

    MISC
    calc                          - basic calculator
    log / history                 - show command history (kept between sessions)
    alias NAME = COMMAND          - make your own command, e.g. alias ll = ls
    unalias NAME                  - remove one of your commands
    aliases                       - list your commands
    TAB                           - complete a command or file name
    !! / last command             - repeat last command
    yes / repeat / loop           - repeat input forever
    help / sos / save me          - show this menu
    exit                          - quit Py-Shell

    ===========================================
    """)

#checks if a site/ip is up

def Ping(ipdomain =None):
    if ipdomain is None:
        ipdomain = input("What's the name ?")

    print('-'*60)
    if not ipdomain or ' ' in ipdomain or '.' not in ipdomain:
        print ('INVALID INPUT TRY AGIAN.')
        print('-'*60)
        return1 = False
    else:
        return1 = True
        if not sys.platform.startswith('win'):
            flag = '-c'
        else:
            flag = '-n'
        pingcommand =  ['ping' , flag, '1', ipdomain]
        result = subprocess.run(pingcommand, capture_output=True, text=True)
        if return1 == True:
            print (result.stdout)
        else:
            print ('cant reach')

#my alternative to the up arrow on windows

def up():
    if len(history) < 2:
        print('No history yet.')
    else:
        print(history[-2])

#zips a file

def zipfunc():
    zip_name = input('Enter zip file name (include .zip): ')
    zip_dir = input('Enter folder to zip: ')
    with zipfile.ZipFile(zip_name, 'w') as z:
        for root, dirs, files in os.walk(zip_dir):
            for file in files:
                z.write(os.path.join(root, file))
    print(f"Zipped {zip_dir} into {zip_name}.")

#unzips a file

def unzip():
    zip_name = input('Enter zip file name to extract: ')
    extract_dir = input('Enter folder to extract to: ')
    with zipfile.ZipFile(zip_name, 'r') as contents:
        contents.extractall(extract_dir)
    print(f"Extracted {zip_name} to {extract_dir}.")

def raw(cmd=None):
    if cmd is None:
        cmd = input("Enter command: ")
    os.system(cmd)

#My second project ever basic two digit calc

def calc():
    try:
        A = int(input('1st number = '))
        B = int(input('2nd number = '))
    except ValueError:
        print('Numbers only please.')
        return
    op = input('operation + - * / = ')
    if op == '+':
        ans = A + B
    elif op == '-':
        ans = A - B
    elif op == '/':
        ans = A / B
    elif op == '*':
        ans = A * B
    else:
        print('invalid input')
        return
    print(f'Answer is {ans}')
#your own commands, saved between sessions

def load_aliases():
    try:
        return json.loads(ALIAS_FILE.read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_aliases():
    ALIAS_FILE.write_text(json.dumps(aliases, indent=2), encoding='utf-8')


def alias(*words):
    line = ' '.join(words)
    if '=' not in line:
        print("Use it like this: alias ll = ls")
        return
    name, target = (part.strip() for part in line.split('=', 1))
    if not name or not target:
        print("Use it like this: alias ll = ls")
        return
    if name.lower() in commands:
        print(f"'{name}' is already a built-in command.")
        return
    aliases[name.lower()] = target
    save_aliases()
    print(f"'{name}' now runs: {target}")


def unalias(name=None):
    if name is None:
        name = input("Which one ?")
    if aliases.pop(name.lower(), None) is None:
        print(f"No command called '{name}'.")
        return
    save_aliases()
    print(f"Removed '{name}'.")


def list_aliases():
    if not aliases:
        print("You haven't made any. Try: alias ll = ls")
    for name, target in sorted(aliases.items()):
        print(f"{name:<15} -> {target}")


aliases = load_aliases()

#Command dictionary
commands = {
#File managment
	'ls': ls,
	'list files': ls,
	'files': ls,
	'current': ls,
	'cd': cd,
	'change folder': cd,
	'change directory': cd,
	'switch directory': cd,
	'switch folder': cd,
	'mkdir': mkdir,
	'make folder': mkdir,
	'make directory': mkdir,
	'new folder': mkdir,
	'new directory': mkdir,
	'rmdir': rmdir,
	'remove folder': rmdir,
	'remove directory': rmdir,
	'destroy folder': rmdir,
	'destroy directory': rmdir,
	'cp': cp,
	'copy': cp,
	'copy file': cp,
	'copy files': cp,
	'duplicate': cp,
	'reproduce':cp,
	'mv': mv,
	'move': mv,
	'move file': mv,
	'move files': mv,
	'rename': mv,
	'transport': mv,
	'rm': rm,
	'remove': rm,
	'remove file': rm,
	'remove files': rm,
	'destroy files': rm,
        'destroy file': rm,
        'destroy': rm,


	'yes': yes,
	'repeat': yes,
	'loop': yes,
	'who am i': who_am_i,
	'identity': who_am_i,


	'clr': clr,
	'clear': clr,
	'file tree': file_tree,
        'tree': file_tree,


	'disk': disk,
	'space': disk,


	'search': search,


	'fff': fff,
	'fake fast fetch': fff,
        'fakefastfetch': fff,


	'log': log,
	'history': log,
	'cmd': log,

	'cat': peek,
	'peek': peek,

	'time': date,

	'file info': file_info,
	'help': help,
	'sos':help,
	'save me': help,
	'connect':Ping,
	'ping': Ping,
	'!!': up,
	'zip': zipfunc,
	'archive': zipfunc,
	'unzip': unzip,
	'unarchive': unzip,
	'raw': raw,
    'bash': raw,
    'shell': raw,
    'terminal': raw,
	'calc': calc,
	'undo': undo,
	'trash': trash,
	'recycle': trash,
	'empty trash': empty_trash,
	'alias': alias,
	'unalias': unalias,
	'aliases': list_aliases,
}


#tab completion: command names first, then file names

def complete(text, state):
    line = readline.get_line_buffer()
    before = line[:readline.get_begidx()].lower()
    # Next word of any command (or alias) whose name starts with what's typed so far.
    options = set()
    for name in list(commands) + list(aliases):
        if name.startswith(before) and len(name) > len(before):
            word = name[len(before):].split(' ')[0]
            if word.startswith(text.lower()):
                options.add(word)
    # After a command, complete file and folder names.
    if before.strip():
        folder, _, partial = text.rpartition(os.sep)
        try:
            entries = os.listdir(os.path.expanduser(folder) or '.')
        except OSError:
            entries = []
        for entry in entries:
            if entry.startswith(partial):
                full = os.path.join(folder, entry) if folder else entry
                options.add(full + (os.sep if os.path.isdir(os.path.expanduser(full)) else ''))
    options = sorted(options)
    return options[state] if state < len(options) else None


def setup_readline():
    if readline is None:
        return
    try:
        readline.read_history_file(HISTORY_FILE)
    except (FileNotFoundError, OSError):
        pass
    readline.set_history_length(1000)
    readline.set_completer(complete)
    readline.set_completer_delims(' \t')
    if 'libedit' in (readline.__doc__ or ''):
        readline.parse_and_bind('bind ^I rl_complete')  # macOS
    else:
        readline.parse_and_bind('tab: complete')


def save_history():
    if readline is not None:
        try:
            readline.write_history_file(HISTORY_FILE)
        except OSError:
            pass


def run(command):
    """Run one line: an alias, a built-in command, or say it wasn't recognised."""
    try:
        parts = shlex.split(command)
    except ValueError:
        print("Invalid input.")
        return
    if not parts:
        return

    first = parts[0].lower()
    if first in aliases:
        run(aliases[first] + ' ' + ' '.join(shlex.quote(p) for p in parts[1:]))
        return

    # check longest match first
    for i in range(len(parts), 0, -1):
        candidate = ' '.join(parts[:i]).lower()
        if candidate in commands:
            try:
                commands[candidate](*parts[i:])
            except KeyboardInterrupt:
                print("\nStopped.")
            except TypeError:
                print(f"'{candidate}' doesn't take that many words. Type 'help' to see how it's used.")
            except Exception as e:  # one broken command shouldn't close the whole shell
                print(f"That didn't work: {e}")
            return

    print("Command not recognized. Please try again.")


history = []
try:
    history = HISTORY_FILE.read_text(encoding='utf-8').splitlines()[-1000:]
except FileNotFoundError:
    pass
setup_readline()

while True:
    print(os.getcwd())
    try:
        command = input(f"{getpass.getuser()}@{platform.node()} - ")
    except (EOFError, KeyboardInterrupt):
        print("\nExiting the program. Goodbye!")
        break

    if command.strip().lower() == 'exit':
        print("Exiting the program. Goodbye!")
        break

    if not command.strip():
        continue
    history.append(command)
    kept = readline.get_current_history_length() if readline else 0

    run(command)

    if readline is None:
        with open(HISTORY_FILE, 'a', encoding='utf-8') as f:
            f.write(command + '\n')
    else:
        # Answers typed into prompts (y/n, numbers) aren't commands: keep them out of the up-arrow history.
        while readline.get_current_history_length() > kept:
            readline.remove_history_item(readline.get_current_history_length() - 1)
        save_history()
