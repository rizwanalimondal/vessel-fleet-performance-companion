"""Exercise 16.5: the change since the last hull event, with its interval, and the fuel it costs."""
import duckdb
import pandas as pd

from hull_monthly import calm_sea_days
from trend import last_hull_event, trend_since

AS_OF = pd.Timestamp("2026-07-01")
status = pd.read_csv("results/report/status.csv")
rows = []
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    for vessel in status["vessel"]:
        days = calm_sea_days(vessel)
        days = days[days["report_utc"] < AS_OF]
        event = last_hull_event(vessel, AS_OF)
        t = trend_since(days, event["event_date"])
        fuel = con.execute("""SELECT sum(me_foc_mt) / 3 FROM reports WHERE vessel = ?
                              AND report_utc >= ? - INTERVAL 3 MONTH AND report_utc < ?""",
                           [vessel, AS_OF, AS_OF]).fetchall()[0][0]
        row = {"vessel": vessel, "change_pts": t["slope"] * t["months"], "change_low": t["low"] * t["months"],
               "change_high": t["high"] * t["months"], "me_fuel_t_month": fuel}
        for key, change in [("fuel_hull_t_month", row["change_pts"]), ("fuel_hull_low", row["change_low"]),
                            ("fuel_hull_high", row["change_high"])]:
            extra = (1 + change / 100) ** -3 - 1               # Listing 16.1: power at constant speed
            row[key] = fuel * extra / (1 + extra)
        rows.append(row)
extra = pd.DataFrame(rows)
new = extra.drop(columns="me_fuel_t_month")
status = status.drop(columns=[c for c in new.columns if c != "vessel" and c in status.columns])
status = status.merge(new, on="vessel")
status.to_csv("results/report/status.csv", index=False, date_format="%Y-%m-%d", float_format="%.2f")
print(extra.round(2).to_string(index=False))
