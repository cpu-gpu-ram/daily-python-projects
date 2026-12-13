import csv, json, os, re, sys, threading, time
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
DB_PATH = Path(sys.executable if getattr(sys, "frozen", False) else __file__).with_name("sims.json")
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
        }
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
        due = [s for s in self.sims if s.days_left() is not None and s.days_left() <= 7]
        if due:
            panel("ATTENTION", [f"{s.label} {DIM}{s.number}{RST}  {s.status()}" for s in due], YLW)
    def menu(self):
        panel("MENU", [
            f"{CYN}1{RST} List       {CYN}2{RST} Add SIM     {CYN}3{RST} Top up",
            f"{CYN}4{RST} Spend      {CYN}5{RST} Details     {CYN}6{RST} Paste USSD",
            f"{CYN}7{RST} Lookup     {CYN}8{RST} Export      {CYN}9{RST} Remove    {CYN}0{RST} Quit",
        ], BLU)
    def run(self):
        banner()
        progress("Loading number metadata")
        progress("Opening vault")
        notify(f"{len(self.sims)} SIM(s) loaded", "ok")
        self.alerts()
        while True:
            self.menu()
            choice = ask("Choose")
            if choice == "0":
                return notify("Goodbye", "info")
            self.actions.get(choice, lambda: notify("Unknown option", "err"))()
if __name__ == "__main__":
    try:
        App().run()
    except (KeyboardInterrupt, EOFError):
        print()
