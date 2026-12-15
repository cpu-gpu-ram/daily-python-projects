"""SIM Tracker 1.1: expiry reminders, monthly summary, CSV import, backup/restore, window mode."""
import argparse, csv, json, os, re, shutil, subprocess, sys, threading, time
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
from datetime import date, datetime
from pathlib import Path
try:
    import phonenumbers
    from phonenumbers import carrier, geocoder, timezone, PhoneNumberType as PNT
except ImportError:
    sys.exit("Missing dependency. Run: pip install phonenumbers")
TTY = sys.stdout.isatty()
if os.name == "nt":
    os.system("")
def esc(code):
    return f"\033[{code}m" if TTY else ""
RST, BOLD, DIM = esc(0), esc(1), esc(2)
RED, GRN, YLW, BLU, MAG, CYN = (esc(c) for c in (91, 92, 93, 94, 95, 96))
ANSI = re.compile(r"\x1b\[[0-9;]*m")
WIDTH = 68
FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
LOGO = (" ┏━┓╻┏┳┓   ╺┳╸┏━┓┏━┓┏━╸╻┏ ┏━╸┏━┓", " ┗━┓┃┃┃┃    ┃ ┣┳┛┣━┫┃  ┣┻┓┣╸ ┣┳┛", " ┗━┛╹╹ ╹    ╹ ╹┗╸╹ ╹┗━╸╹ ╹┗━╸╹┗╸")
LINE_TYPES = {getattr(PNT, n): n.replace("_", " ").title() for n in dir(PNT) if n.isupper() and isinstance(getattr(PNT, n), int)}
VERSION = "1.1"
DB_PATH = Path(sys.executable if getattr(sys, "frozen", False) else __file__).with_name("sims.json")
BACKUP_DIR = DB_PATH.with_name("sim-backups")
SETTINGS_PATH = DB_PATH.with_name("sims-settings.json")
DEFAULT_SETTINGS = {"remind_days": 7, "low_balance": 1.0}
def vlen(s):
    return len(ANSI.sub("", s))
def pad(s, n):
    return s + " " * max(0, n - vlen(s))
def panel(title, rows, color=CYN):
    inner = WIDTH - 2
    head = f"─ {BOLD}{title}{RST}{color} "
    print(f"{color}╭{head}{'─' * (inner - vlen(head))}╮{RST}")
    for r in rows:
        print(f"{color}│{RST} {pad(r, inner - 2)} {color}│{RST}")
    print(f"{color}╰{'─' * inner}╯{RST}")
def kv(info, title, color=CYN):
    panel(title, [f"{DIM}{k.replace('_', ' ').title():<22}{RST}{v}" for k, v in info.items()], color)
def notify(msg, kind="info"):
    icon, col = {"ok": ("✔", GRN), "warn": ("▲", YLW), "err": ("✘", RED), "info": ("●", BLU)}[kind]
    print(f"{col}{icon}{RST} {msg}")
@contextmanager
def spinner(msg, hold=0.7):
    if not TTY:
        yield
        return
    stop = threading.Event()
    def spin():
        i = 0
        while not stop.is_set():
            sys.stdout.write(f"\r{CYN}{FRAMES[i % len(FRAMES)]}{RST} {msg}")
            sys.stdout.flush()
            i += 1
            time.sleep(0.07)
    worker = threading.Thread(target=spin, daemon=True)
    worker.start()
    try:
        yield
        time.sleep(hold)
    finally:
        stop.set()
        worker.join()
        sys.stdout.write(f"\r\033[K{GRN}✔{RST} {msg}\n")
def progress(msg, steps=28, delay=0.018):
    if not TTY:
        return
    for i in range(steps + 1):
        pct = i / steps
        bar = "█" * i + "░" * (steps - i)
        sys.stdout.write(f"\r{DIM}{msg:<24}{RST}{CYN}{bar}{RST} {int(pct * 100):>3}%")
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\n")
def banner():
    for i, line in enumerate(LOGO):
        print(f"{(CYN, BLU, MAG)[i]}{BOLD}{line}{RST}")
    print(f"{DIM} SIM management & number intelligence{RST}\n")
def luhn_ok(num):
    total = 0
    for i, ch in enumerate(reversed(num)):
        n = int(ch)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
    return total % 10 == 0
def lookup_number(raw):
    try:
        n = phonenumbers.parse(raw, None)
    except phonenumbers.NumberParseException as e:
        return {"error": str(e)}
    fmt = phonenumbers.PhoneNumberFormat
    return {
        "valid": phonenumbers.is_valid_number(n),
        "possible": phonenumbers.is_possible_number(n),
        "country_code": f"+{n.country_code}",
        "region": phonenumbers.region_code_for_number(n),
        "location": geocoder.description_for_number(n, "en"),
        "carrier_original": carrier.name_for_number(n, "en"),
        "line_type": LINE_TYPES.get(phonenumbers.number_type(n), "Unknown"),
        "timezones": ", ".join(timezone.time_zones_for_number(n)),
        "e164": phonenumbers.format_number(n, fmt.E164),
        "international": phonenumbers.format_number(n, fmt.INTERNATIONAL),
        "national": phonenumbers.format_number(n, fmt.NATIONAL),
    }
def decode_iccid(raw):
    d = re.sub(r"\D", "", raw)
    if len(d) not in (18, 19, 20) or not d.startswith("89"):
        return {"error": "ICCID must be 18-20 digits starting with 89"}
    body, cc, region = d[2:], "", "unknown"
    for ln in (1, 2, 3):
        code = int(body[:ln])
        if body[0] != "0" and code in phonenumbers.COUNTRY_CODE_TO_REGION_CODE:
            cc, region = body[:ln], phonenumbers.COUNTRY_CODE_TO_REGION_CODE[code][0]
            break
    return {
        "industry": "Telecommunications (89)",
        "country_calling_code": f"+{cc}" if cc else "unknown",
        "country_region": region,
        "issuer_and_account": body[len(cc):-1],
        "check_digit": d[-1],
        "luhn_valid": luhn_ok(d),
        "length": len(d),
    }
def parse_ussd(text):
    out = {}
    if m := re.search(r"(?:bal(?:ance)?|credit|airtime)\D{0,15}?([\d,]+(?:\.\d+)?)", text, re.I):
        out["balance"] = float(m.group(1).replace(",", ""))
    if m := re.search(r"(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", text):
        for f in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y"):
            try:
                out["expiry"] = datetime.strptime(m.group(1), f).date().isoformat()
                break
            except ValueError:
                continue
    if m := re.search(r"([\d.]+)\s?(MB|GB)", text, re.I):
        out["data"] = f"{m.group(1)} {m.group(2).upper()}"
    return out
@dataclass
class Sim:
    label: str
    network: str
    number: str
    iccid: str = ""
    balance: float = 0.0
    expiry: str = ""
    data: str = ""
    lookup: dict = field(default_factory=dict)
    log: list = field(default_factory=list)
    def days_left(self):
        return (date.fromisoformat(self.expiry) - date.today()).days if self.expiry else None
    def status(self):
        d = self.days_left()
        if d is None:
            return f"{DIM}no expiry{RST}"
        if d < 0:
            return f"{RED}expired {-d}d ago{RST}"
        if d <= 7:
            return f"{YLW}{d}d left{RST}"
        return f"{GRN}{d}d left{RST}"
    def spent(self):
        return sum(e["amount"] for e in self.log if e["type"] == "spend")
class Store:
    def __init__(self, path):
        self.path = path
        self.sims = [Sim(**s) for s in json.loads(path.read_text())] if path.exists() else []
    def save(self):
        self.path.write_text(json.dumps([asdict(s) for s in self.sims], indent=2))
    def export_csv(self):
        out = self.path.with_name("sims.csv")
        with out.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["label", "network", "number", "iccid", "balance", "expiry", "data"])
            w.writerows([s.label, s.network, s.number, s.iccid, s.balance, s.expiry, s.data] for s in self.sims)
        return out
    def import_csv(self, path):
        """Add SIMs from a CSV like the one export writes. A row whose number is already saved updates that SIM."""
        added = updated = 0
        with Path(path).open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                number = (row.get("number") or "").strip()
                if not number:
                    continue
                try:
                    balance = float(row.get("balance") or 0)
                except ValueError:
                    balance = 0.0
                fields = {"label": row.get("label") or "SIM", "network": row.get("network") or "", "iccid": row.get("iccid") or "",
                          "balance": balance, "expiry": row.get("expiry") or "", "data": row.get("data") or ""}
                existing = next((s for s in self.sims if s.number == number), None)
                if existing:
                    for k, v in fields.items():
                        setattr(existing, k, v)
                    updated += 1
                else:
                    self.sims.append(Sim(number=number, **fields))
                    added += 1
        self.save()
        return added, updated
    def backup(self):
        BACKUP_DIR.mkdir(exist_ok=True)
        stamp = f"{datetime.now():%Y%m%d-%H%M%S}"
        out = BACKUP_DIR / f"sims-{stamp}.json"
        n = 2
        while out.exists():  # two backups in the same second get their own files
            out = BACKUP_DIR / f"sims-{stamp}-{n}.json"
            n += 1
        if self.path.exists():
            shutil.copy2(self.path, out)
        else:
            out.write_text("[]")
        return out
    def backups(self):
        return sorted(BACKUP_DIR.glob("sims-*.json"), reverse=True) if BACKUP_DIR.exists() else []
    def restore(self, backup_path):
        chosen = Path(backup_path).read_text()  # read it before anything else touches the folder
        safety = self.backup()  # the current data is backed up first, so a restore can be undone
        self.path.write_text(chosen)
        self.sims = [Sim(**x) for x in json.loads(chosen)]
        return safety
def load_settings():
    try:
        return {**DEFAULT_SETTINGS, **json.loads(SETTINGS_PATH.read_text())}
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULT_SETTINGS)
def save_settings(settings):
    SETTINGS_PATH.write_text(json.dumps(settings, indent=2))
def reminders(sims, settings):
    """Plain-text warnings: SIMs expiring soon or already expired, and low balances."""
    out = []
    for s in sims:
        d = s.days_left()
        if d is not None and d < 0:
            out.append(f"{s.label} ({s.number}) expired {-d} day(s) ago")
        elif d is not None and d <= settings["remind_days"]:
            out.append(f"{s.label} ({s.number}) expires in {d} day(s), on {s.expiry}")
        if s.balance < settings["low_balance"]:
            out.append(f"{s.label} ({s.number}) balance is low: {s.balance:.2f}")
    return out
def desktop_notify(title, body):
    """Best-effort pop-up notification; quietly does nothing if the system has no way to show one."""
    try:
        if sys.platform == "darwin":
            subprocess.run(["osascript", "-e", f'display notification {json.dumps(body)} with title {json.dumps(title)}'], timeout=10)
        elif os.name == "nt":
            ps = ("[reflection.assembly]::loadwithpartialname('System.Windows.Forms') | Out-Null;"
                  "$n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information;"
                  f"$n.Visible = $true; $n.ShowBalloonTip(10000, {json.dumps(title)}, {json.dumps(body)}, 'Info'); Start-Sleep 11")
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=30)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", title, body], timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass
def monthly(sims):
    """{month: {label: (spent, topped_up)}} from every SIM's log."""
    table = {}
    for s in sims:
        for e in s.log:
            month = e["date"][:7]
            spent, topped = table.setdefault(month, {}).get(s.label, (0.0, 0.0))
            if e["type"] == "spend":
                spent += e["amount"]
            else:
                topped += e["amount"]
            table[month][s.label] = (spent, topped)
    return dict(sorted(table.items(), reverse=True))
def ask(label, default=""):
    hint = f" {DIM}[{default}]{RST}" if default else ""
    return input(f"{BLU}?{RST} {label}{hint} {CYN}›{RST} ").strip() or default
def ask_float(label):
    try:
        return float(ask(label, "0"))
    except ValueError:
        notify("Not a number, using 0", "warn")
        return 0.0
def ask_date(label):
    while True:
        raw = ask(label)
        if not raw:
            return ""
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            notify("Use YYYY-MM-DD", "warn")
class App:
    def __init__(self):
        self.store = Store(DB_PATH)
        self.actions = {
            "1": self.list_sims, "2": self.add, "3": lambda: self.move("top up"), "4": lambda: self.move("spend"),
            "5": self.details, "6": self.ussd, "7": self.quick_lookup, "8": self.export, "9": self.remove,
            "s": self.summary, "i": self.import_csv, "b": self.backup, "r": self.restore, "w": self.window, "t": self.settings_menu,
        }
        self.settings = load_settings()
    @property
    def sims(self):
        return self.store.sims
    def pick(self):
        if not self.sims:
            return notify("No SIMs yet. Add one first.", "warn")
        self.list_sims()
        try:
            return self.sims[int(ask("Select #")) - 1]
        except (ValueError, IndexError):
            notify("Invalid selection", "err")
    def list_sims(self):
        if not self.sims:
            return notify("No SIMs yet.", "warn")
        rows = [f"{DIM}{'#':<3}{'LABEL':<11}{'NETWORK':<11}{'NUMBER':<16}{'BALANCE':>9}  STATUS{RST}"]
        for i, s in enumerate(self.sims, 1):
            col = RED if s.balance < 1 else GRN
            rows.append(f"{i:<3}{s.label[:10]:<11}{s.network[:10]:<11}{s.number[:15]:<16}{col}{s.balance:>9.2f}{RST}  {s.status()}")
        panel("YOUR SIMS", rows)
    def add(self):
        number = ask("Phone number (+country code)")
        info = {}
        if number:
            with spinner("Reading number metadata"):
                info = lookup_number(number)
            if "error" in info:
                notify(info["error"], "warn")
                info = {}
            else:
                kv(info, "DETECTED", GRN)
        iccid = ask("ICCID (optional)")
        if iccid:
            with spinner("Decoding ICCID"):
                decoded = decode_iccid(iccid)
            kv(decoded, "ICCID", MAG)
        sim = Sim(
            label=ask("Label", "SIM"),
            network=ask("Network", info.get("carrier_original", "")),
            number=info.get("e164", number),
            iccid=iccid,
            balance=ask_float("Starting balance"),
            expiry=ask_date("Expiry YYYY-MM-DD"),
            lookup=info,
        )
        self.sims.append(sim)
        self.store.save()
        notify(f"Added {sim.label}", "ok")
    def move(self, kind):
        sim = self.pick()
        if not sim:
            return
        amount = ask_float(f"Amount to {kind}")
        sim.balance += amount if kind == "top up" else -amount
        sim.log.append({"date": date.today().isoformat(), "type": kind, "amount": amount})
        if kind == "top up":
            sim.expiry = ask_date("New expiry") or sim.expiry
        with spinner("Saving"):
            self.store.save()
        notify(f"Balance is now {sim.balance:.2f}", "ok")
    def details(self):
        sim = self.pick()
        if not sim:
            return
        core = {"network": sim.network, "number": sim.number, "balance": f"{sim.balance:.2f}", "expiry": sim.expiry or "-", "status": sim.status(), "data": sim.data or "-", "total_spent": f"{sim.spent():.2f}"}
        kv(core, sim.label.upper())
        if sim.lookup:
            kv(sim.lookup, "NUMBER INTELLIGENCE", GRN)
        if sim.iccid:
            kv(decode_iccid(sim.iccid), "ICCID", MAG)
        if sim.log:
            panel("HISTORY", [f"{e['date']}  {e['type']:<7} {e['amount']:>10.2f}" for e in sim.log[-10:]], YLW)
    def ussd(self):
        sim = self.pick()
        if not sim:
            return
        text = ask("Paste carrier reply")
        with spinner("Parsing response"):
            got = parse_ussd(text)
        if not got:
            return notify("Nothing recognised in that reply", "warn")
        sim.balance = got.get("balance", sim.balance)
        sim.expiry = got.get("expiry", sim.expiry)
        sim.data = got.get("data", sim.data)
        self.store.save()
        kv(got, "IMPORTED", GRN)
    def quick_lookup(self):
        raw = ask("Number or ICCID")
        digits = re.sub(r"\D", "", raw)
        is_iccid = digits.startswith("89") and len(digits) >= 18
        with spinner("Querying offline database"):
            info = decode_iccid(raw) if is_iccid else lookup_number(raw)
        kv(info, "ICCID" if is_iccid else "NUMBER", MAG if is_iccid else GRN)
    def export(self):
        with spinner("Exporting CSV"):
            out = self.store.export_csv()
        notify(f"Saved {out}", "ok")
    def remove(self):
        sim = self.pick()
        if sim and ask(f"Delete {sim.label}? (y/n)", "n").lower() == "y":
            self.sims.remove(sim)
            self.store.save()
            notify("Removed", "ok")
    def alerts(self):
        due = reminders(self.sims, self.settings)
        if due:
            panel("ATTENTION", due, YLW)
    def summary(self):
        table = monthly(self.sims)
        if not table:
            return notify("No top-ups or spending recorded yet.", "warn")
        rows = [f"{DIM}{'MONTH':<9}{'SIM':<16}{'SPENT':>12}{'TOPPED UP':>14}{RST}"]
        for month, per_sim in list(table.items())[:12]:
            total_spent = sum(v[0] for v in per_sim.values())
            for label, (spent, topped) in sorted(per_sim.items()):
                rows.append(f"{month:<9}{label[:15]:<16}{spent:>12.2f}{topped:>14.2f}")
                month = ""
            rows.append(f"{'':<9}{DIM}{'total':<16}{RST}{BOLD}{total_spent:>12.2f}{RST}")
        panel("MONTHLY SUMMARY", rows, YLW)
    def import_csv(self):
        path = ask("CSV file to import", str(DB_PATH.with_name("sims.csv")))
        if not Path(path).is_file():
            return notify(f"No file at {path}", "err")
        safety = self.store.backup()
        try:
            added, updated = self.store.import_csv(path)
        except (OSError, csv.Error, KeyError) as e:
            return notify(f"Couldn't read that CSV: {e}", "err")
        notify(f"Imported: {added} new, {updated} updated. Backup of the old data: {safety.name}", "ok")
    def backup(self):
        with spinner("Backing up"):
            out = self.store.backup()
        notify(f"Saved {out}", "ok")
    def restore(self):
        files = self.store.backups()
        if not files:
            return notify("No backups yet. Use b to make one.", "warn")
        panel("BACKUPS", [f"{i:<3}{f.name}  {DIM}{len(json.loads(f.read_text()))} SIM(s){RST}" for i, f in enumerate(files[:15], 1)], MAG)
        try:
            chosen = files[int(ask("Restore #")) - 1]
        except (ValueError, IndexError):
            return notify("Invalid selection", "err")
        if ask(f"Replace your current SIMs with {chosen.name}? (y/n)", "n").lower() != "y":
            return notify("Cancelled", "info")
        safety = self.store.restore(chosen)
        notify(f"Restored. Your previous data was saved as {safety.name}", "ok")
    def settings_menu(self):
        try:
            self.settings["remind_days"] = int(ask("Warn how many days before expiry", str(self.settings["remind_days"])))
            self.settings["low_balance"] = float(ask("Warn when balance is below", str(self.settings["low_balance"])))
        except ValueError:
            return notify("Numbers only", "err")
        save_settings(self.settings)
        notify("Saved", "ok")
    def window(self):
        open_window(self.store, self.settings)
    def menu(self):
        panel("MENU", [
            f"{CYN}1{RST} List       {CYN}2{RST} Add SIM     {CYN}3{RST} Top up",
            f"{CYN}4{RST} Spend      {CYN}5{RST} Details     {CYN}6{RST} Paste USSD",
            f"{CYN}7{RST} Lookup     {CYN}8{RST} Export      {CYN}9{RST} Remove",
            f"{CYN}s{RST} Summary    {CYN}i{RST} Import CSV  {CYN}b{RST} Backup    {CYN}r{RST} Restore",
            f"{CYN}t{RST} Reminders  {CYN}w{RST} Window      {CYN}0{RST} Quit",
        ], BLU)
    def run(self):
        banner()
        progress("Loading number metadata")
        progress("Opening vault")
        notify(f"{len(self.sims)} SIM(s) loaded", "ok")
        self.alerts()
        while True:
            self.menu()
            choice = ask("Choose").lower()
            if choice == "0":
                return notify("Goodbye", "info")
            self.actions.get(choice, lambda: notify("Unknown option", "err"))()
def open_window(store, settings):
    """A simple window version: the same SIMs and data file, with buttons instead of a menu."""
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox, simpledialog, filedialog
    except ImportError:
        return notify("This Python has no tkinter, so the window can't open.", "err")
    root = tk.Tk()
    root.title(f"SIM Tracker {VERSION}")
    root.geometry("820x460")
    cols = ("label", "network", "number", "balance", "expiry", "status")
    tree = ttk.Treeview(root, columns=cols, show="headings", selectmode="browse")
    for c, w in zip(cols, (110, 110, 160, 90, 100, 170)):
        tree.heading(c, text=c.title())
        tree.column(c, width=w, anchor="e" if c == "balance" else "w")
    tree.pack(fill="both", expand=True, padx=8, pady=(8, 4))
    note = tk.StringVar()
    ttk.Label(root, textvariable=note, foreground="#9a5b00").pack(fill="x", padx=8)
    def plain_status(sim):
        d = sim.days_left()
        return "no expiry" if d is None else (f"expired {-d}d ago" if d < 0 else f"{d}d left")
    def refresh():
        tree.delete(*tree.get_children())
        for i, sim in enumerate(store.sims):
            tree.insert("", "end", iid=str(i), values=(sim.label, sim.network, sim.number, f"{sim.balance:.2f}", sim.expiry or "-", plain_status(sim)))
        due = reminders(store.sims, settings)
        note.set(("Attention: " + "; ".join(due)) if due else "")
    def selected():
        sel = tree.selection()
        if not sel:
            messagebox.showinfo("SIM Tracker", "Pick a SIM in the list first.")
            return None
        return store.sims[int(sel[0])]
    def add():
        number = simpledialog.askstring("Add SIM", "Phone number (+country code):", parent=root)
        if not number:
            return
        info = lookup_number(number)
        if "error" in info:
            info = {}
        label = simpledialog.askstring("Add SIM", "Label:", initialvalue="SIM", parent=root) or "SIM"
        network = simpledialog.askstring("Add SIM", "Network:", initialvalue=info.get("carrier_original", ""), parent=root) or ""
        balance = simpledialog.askfloat("Add SIM", "Starting balance:", initialvalue=0.0, parent=root) or 0.0
        expiry = simpledialog.askstring("Add SIM", "Expiry (YYYY-MM-DD, blank for none):", parent=root) or ""
        try:
            expiry = datetime.strptime(expiry, "%Y-%m-%d").date().isoformat() if expiry else ""
        except ValueError:
            messagebox.showwarning("SIM Tracker", "Expiry ignored: use YYYY-MM-DD.")
            expiry = ""
        store.sims.append(Sim(label=label, network=network, number=info.get("e164", number), balance=balance, expiry=expiry, lookup=info))
        store.save()
        refresh()
    def money(kind):
        sim = selected()
        if not sim:
            return
        amount = simpledialog.askfloat(kind.title(), f"Amount to {kind}:", parent=root)
        if amount is None:
            return
        sim.balance += amount if kind == "top up" else -amount
        sim.log.append({"date": date.today().isoformat(), "type": kind, "amount": amount})
        store.save()
        refresh()
    def remove():
        sim = selected()
        if sim and messagebox.askyesno("Remove", f"Delete {sim.label}?"):
            store.sims.remove(sim)
            store.save()
            refresh()
    def summary():
        table = monthly(store.sims)
        lines = [f"{m}: " + ", ".join(f"{k} spent {v[0]:.2f}" for k, v in sorted(per.items())) for m, per in list(table.items())[:12]]
        messagebox.showinfo("Monthly summary", "\n".join(lines) or "No top-ups or spending recorded yet.")
    def do_import():
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if path:
            store.backup()
            added, updated = store.import_csv(path)
            refresh()
            messagebox.showinfo("Import", f"{added} new, {updated} updated.")
    def do_backup():
        messagebox.showinfo("Backup", f"Saved {store.backup().name}")
    bar = ttk.Frame(root)
    bar.pack(fill="x", padx=8, pady=8)
    for text, cmd in (("Add", add), ("Top up", lambda: money("top up")), ("Spend", lambda: money("spend")), ("Remove", remove),
                      ("Summary", summary), ("Import CSV", do_import), ("Export CSV", lambda: messagebox.showinfo("Export", f"Saved {store.export_csv()}")),
                      ("Backup", do_backup)):
        ttk.Button(bar, text=text, command=cmd).pack(side="left", padx=(0, 6))
    refresh()
    root.mainloop()
def main():
    parser = argparse.ArgumentParser(description="Track prepaid SIM cards.")
    parser.add_argument("--window", action="store_true", help="open the window version")
    parser.add_argument("--check", action="store_true", help="print reminders (and show a pop-up) then exit; for scheduled runs")
    parser.add_argument("--version", action="version", version=f"SIM Tracker {VERSION}")
    args = parser.parse_args()
    if args.check:
        due = reminders(Store(DB_PATH).sims, load_settings())
        for line in due:
            print(line)
        if due:
            desktop_notify("SIM Tracker", "\n".join(due[:5]))
        sys.exit(1 if due else 0)
    if args.window:
        open_window(Store(DB_PATH), load_settings())
        return
    try:
        App().run()
    except (KeyboardInterrupt, EOFError):
        print()
if __name__ == "__main__":
    main()
