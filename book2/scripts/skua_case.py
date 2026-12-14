"""MT Skua in June 2026: what the daily chart showed, and what the trend since its dry dock says."""
import duckdb
import pandas as pd

from hull_monthly import calm_sea_days
from trend import last_hull_event, trend_since

days = calm_sea_days("Skua")
days = days[days["report_utc"] < "2026-07-01"]
event = last_hull_event("Skua", pd.Timestamp("2026-07-01"))
t = trend_since(days, event["event_date"])
change = t["slope"] * t["months"]
print(f"daily speed loss since {event['event_date']:%d %b %Y}: standard deviation {days.loc[days['report_utc'] > event['event_date'], 'speed_loss_pct'].std():.2f} points")
print(f"trend {t['slope']:.3f} points a month over {t['months']:.1f} months: change {change:.2f} points")

extra_power = (1 + change / 100) ** -3 - 1
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    fuel = con.execute("""SELECT sum(me_foc_mt) / 3 FROM reports
                          WHERE vessel = 'Skua' AND report_utc >= '2026-04-01' AND report_utc < '2026-07-01'"""
                       ).fetchall()[0][0]
print(f"main-engine fuel {fuel:.0f} t a month; at constant speed {100 * extra_power:.1f} per cent more power, "
      f"about {fuel * extra_power / (1 + extra_power):.0f} t a month of it attributable to the hull")
