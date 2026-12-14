"""Exercise 16.4: the status sentences at the end of 2025 against those of 30 June 2026."""
import pandas as pd

from hull_monthly import calm_sea_days
from trend import last_hull_event, sentence, trend_since

PREFIX = {"Bulk carrier": "MV", "Container ship": "MV", "Oil tanker": "MT"}
ships = pd.read_csv("results/report/ships.csv")
for _, ship in ships.iterrows():
    days = calm_sea_days(ship["vessel"])
    lines = []
    for as_of in [pd.Timestamp("2026-01-01"), pd.Timestamp("2026-07-01")]:
        event = last_hull_event(ship["vessel"], as_of)
        t = trend_since(days[days["report_utc"] < as_of], event["event_date"])
        lines.append(sentence(ship["name"], event, t))
    kind = lambda text: ("increasing" if "increasing" in text else "decreasing" if "decreasing" in text
                         else "too few" if "too few" in text else "none detectable")
    changed = "CHANGED" if kind(lines[0]) != kind(lines[1]) else "same kind"
    print(f"{ship['name']}: {changed}\n  2025-12-31: {lines[0]}\n  2026-06-30: {lines[1]}")
