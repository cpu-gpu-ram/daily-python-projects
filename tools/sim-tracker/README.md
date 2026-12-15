# SIM Tracker

A terminal app for keeping track of prepaid SIM cards: their numbers, balances, data and expiry dates. It also tells you the carrier, region, time zone and line type of any phone number, offline.

## Run

```bash
pip install -r requirements.txt
```

```bash
python sim_tracker.py            # the terminal app
python sim_tracker.py --window   # the window version
python sim_tracker.py --check    # just print reminders and exit
```

**Windows .exe:** download `sim-tracker.exe` from the repo's releases, no Python needed. It's built by the "Windows exe" GitHub Action (tag `sim-tracker-v1.1`, or run it from the Actions tab).

## Menu

| Key | Action |
|---|---|
| 1 | List all SIMs |
| 2 | Add a SIM (looks up carrier and region automatically) |
| 3 | Top up balance |
| 4 | Record spending |
| 5 | Show details for one SIM |
| 6 | Paste a USSD reply (e.g. from `*100#`) to pull out balance, data and expiry |
| 7 | Look up any phone number or SIM ICCID (checks the ICCID checksum too) |
| 8 | Export everything to `sims.csv` |
| 9 | Remove a SIM |
| s | Monthly summary: spent and topped up per SIM, per month |
| i | Import SIMs from a CSV (the same format Export writes); a number that's already saved gets updated |
| b | Back up your SIMs to `sim-backups/` |
| r | Restore a backup (your current data is backed up first, so this can be undone) |
| t | Reminder settings: how many days before expiry, and the low-balance amount |
| w | Open the window version |
| 0 | Quit |

## Reminders

On start-up it warns you about SIMs that expire soon (7 days by default), have already expired, or are low on balance. Change both limits with `t`.

To get reminded without opening the app, run `python sim_tracker.py --check` on a timer: Task Scheduler on Windows, or cron on Linux and macOS (for example `0 9 * * * python /path/to/sim_tracker.py --check` for 9am every day). It prints the warnings, shows a desktop pop-up where the system supports it, and exits with code 1 when something needs attention.

## Window version

`python sim_tracker.py --window` (or `w` in the menu) opens a window with your SIMs in a table and buttons for Add, Top up, Spend, Remove, Summary, Import CSV, Export CSV and Backup. It uses the same `sims.json`, so the terminal and the window always agree. It needs tkinter, which comes with Python on Windows and macOS; on Linux install `python3-tk`.

## Data

SIMs are saved to `sims.json` next to the script, backups to `sim-backups/`, and reminder settings to `sims-settings.json`. All of them, and `sims.csv`, are in `.gitignore` so your phone numbers don't get pushed to GitHub.

Number lookups use Google's `phonenumbers` library, which ships its own database, so no internet connection is needed.

## Versions

- **1.1**: expiry and low-balance reminders (with a `--check` mode for scheduled runs), monthly summary, CSV import, backup and restore, the window version, and a Windows .exe. The previous version is in `old-versions/`.
- **1.0**: SIM list, top-ups and spending, USSD parsing, number and ICCID lookup, CSV export.
