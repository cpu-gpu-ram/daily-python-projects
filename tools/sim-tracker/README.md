# SIM Tracker

A terminal app for keeping track of prepaid SIM cards: their numbers, balances, data and expiry dates. It also tells you the carrier, region, time zone and line type of any phone number, offline.

## Run

```bash
pip install -r requirements.txt
```

```bash
python sim_tracker.py
```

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
| 0 | Quit |

On start-up it warns you about any SIM that expires within 7 days.

## Data

SIMs are saved to `sims.json` next to the script. Both `sims.json` and `sims.csv` are in `.gitignore` so your phone numbers don't get pushed to GitHub.

Number lookups use Google's `phonenumbers` library, which ships its own database, so no internet connection is needed.
