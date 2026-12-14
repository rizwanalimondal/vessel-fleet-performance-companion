"""The tables behind the fleet report, written for Power BI to display (Chapter 16)."""
import subprocess
from pathlib import Path

import duckdb
import pandas as pd

from hull_monthly import calm_sea_days, monthly
from trend import all_events, last_hull_event, sentence, trend_since

AS_OF = pd.Timestamp("2026-07-01")
OUT = Path("results/report")
PREFIX = {"Bulk carrier": "MV", "Container ship": "MV", "Oil tanker": "MT"}


def code_version():
    done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return done.stdout.strip() or "unknown"


ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv").sort_values("vessel")
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    ships = ships[ships["vessel"].isin(con.sql("SELECT DISTINCT vessel FROM reports").df()["vessel"])]
    quality = con.execute("""
        SELECT r.vessel, max(r.report_utc) AS data_to,
               count(*) FILTER (WHERE r.report_type = 'NOON' AND r.report_utc >= ? - INTERVAL 90 DAY) AS sea_days,
               count(*) FILTER (WHERE r.report_type = 'NOON' AND r.report_utc >= ? - INTERVAL 90 DAY
                                AND EXISTS (SELECT 1 FROM flags f WHERE f.report_id = r.report_id
                                            AND f.action = 'exclude')) AS excluded,
               count(*) FILTER (WHERE r.report_utc >= ? - INTERVAL 90 DAY
                                AND EXISTS (SELECT 1 FROM flags f WHERE f.report_id = r.report_id
                                            AND f.action = 'query')) AS queries
        FROM reports AS r WHERE r.report_utc < ? GROUP BY r.vessel""", [AS_OF] * 4).df().set_index("vessel")
ships["name"] = ships["ship_type"].map(PREFIX) + " " + ships["vessel"]
notes = pd.read_csv("reference/analyst_notes.csv").set_index("vessel")["decision"]


def decision(t):
    """The entry when the decisions file holds nothing for the ship."""
    if pd.isna(t["slope"]):
        return "No assessment possible."
    if t["high"] < 0:
        return "None recorded."
    return "Data to be checked." if t["low"] > 0 else "None required."

ship_month, status = [], []
for _, ship in ships.iterrows():
    days = calm_sea_days(ship["vessel"])
    days = days[days["report_utc"] < AS_OF]
    ship_month.append(monthly(days).assign(vessel=ship["vessel"]))
    event = last_hull_event(ship["vessel"], AS_OF)
    t = trend_since(days, event["event_date"])
    q = quality.loc[ship["vessel"]]
    status.append({"vessel": ship["vessel"], "status": sentence(ship["name"], event, t),
                   "decision": notes.get(ship["vessel"], decision(t)),
                   "trend_pts_month": t["slope"], "trend_low": t["low"], "trend_high": t["high"],
                   "days_since_event": t["days"], "power_source": days["power_source"].iloc[0],
                   "reference_version": days["version"].iloc[-1], "data_to": q["data_to"],
                   "age_days": (AS_OF - q["data_to"]).total_seconds() / 86400,
                   "excluded_pct": 100 * q["excluded"] / q["sea_days"], "queries_90d": q["queries"]})

events = all_events()
events = events[events["vessel"].isin(ships["vessel"]) & (events["event_date"] < AS_OF)]
events["month"] = events["event_date"].dt.to_period("M").dt.to_timestamp()
ship_month = pd.concat(ship_month, ignore_index=True)
calendar = pd.DataFrame({"month": pd.date_range("2023-01-01", AS_OF, freq="MS", inclusive="left")})
calendar["label"] = calendar["month"].dt.strftime("%b %Y")
run = pd.DataFrame({"as_of": [AS_OF], "generated_utc": [pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%d %H:%M")],
                    "code_version": [code_version()]})

OUT.mkdir(parents=True, exist_ok=True)
tables = {"ships": ships[["vessel", "name", "ship_type", "dwt"]], "calendar": calendar,
          "ship_month": ship_month, "status": pd.DataFrame(status),
          "events": events[["vessel", "event_date", "month", "event_type", "port"]],
          "regulatory_2025": pd.read_csv("results/regulatory_2025.csv"), "run": run}
for name, table in tables.items():
    table.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d", float_format="%.2f")
    print(f"{name + '.csv':22}{len(table):5} rows")
