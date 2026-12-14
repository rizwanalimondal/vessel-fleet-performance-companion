import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

run_day = date.fromisoformat(sys.argv[1])
yesterday = run_day - timedelta(days=1)
new = pd.read_csv(f"data/incoming/fleet_{yesterday}.csv", parse_dates=["report_utc"])
store = Path("data/work/reports.csv")
if store.exists():
    new = pd.concat([pd.read_csv(store, parse_dates=["report_utc"]), new])
new.to_csv(store, index=False)
