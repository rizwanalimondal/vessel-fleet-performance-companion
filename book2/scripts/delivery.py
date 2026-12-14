"""Simulated arrival of the portal's daily files in April 2026, with a nine-day outage."""
import shutil
from datetime import date, timedelta
from pathlib import Path

FEED = Path("data/raw/portal_daily")
INCOMING = Path("data/incoming")
OUTAGE = (date(2026, 4, 13), date(2026, 4, 21))  # files held back by the portal
RESUMED = date(2026, 4, 23)                     # all of them sent before this run


def deliver(run_day):
    """Copy into the incoming folder every file that has arrived by the run on run_day."""
    INCOMING.mkdir(parents=True, exist_ok=True)
    for path in sorted(FEED.glob("fleet_*.csv")):
        day = date.fromisoformat(path.stem[6:])
        held = OUTAGE[0] <= day <= OUTAGE[1] and run_day < RESUMED
        if day < run_day and not held and not (INCOMING / path.name).exists():
            shutil.copy2(path, INCOMING / path.name)


def april():
    return [date(2026, 4, 2) + timedelta(days=n) for n in range(29)]
