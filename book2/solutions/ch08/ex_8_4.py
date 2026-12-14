"""Exercise 8.4: MV Puffin's fuel coefficient on laden days, one panel for each year."""
import pandas as pd

import plots
from common import ship_days

days = ship_days("Puffin")
laden = days[~days["excluded"] & (days["condition"] == "LADEN")].dropna(subset=["fuel_coefficient"])
laden = laden.assign(year=laden["report_utc"].dt.year)
print(laden.groupby("year")["fuel_coefficient"].describe()[["count", "25%", "50%", "75%"]].round(0).to_string())

plots.use_style()
fig, axes = plots.figure(rows=4, height_in=1.3)
low, high = laden["fuel_coefficient"].quantile([0.005, 0.995])
for ax, (year, group) in zip(axes, laden.groupby("year")):
    ax.hist(group["fuel_coefficient"], bins=40, range=(low, high), color="0.5")
    ax.axvline(group["fuel_coefficient"].median(), color="black", linewidth=1)
    ax.set_title(str(year), loc="left")
    ax.set_ylabel("Days")
axes[-1].set_xlabel("Fuel coefficient, laden days")
plots.save(fig, "ex_8_4_puffin_fuel_coefficient")

# medians between the events of the maintenance log and the hidden event
log = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
hidden = pd.read_csv("data/truth/fleet/hidden_events.csv", parse_dates=["start", "end"])
print(log[log["vessel"] == "Puffin"].to_string(index=False))
print(hidden[hidden["vessel"] == "Puffin"].to_string(index=False))
edges = pd.to_datetime(["2023-01-01", "2023-10-17", "2024-06-10", "2024-09-25", "2025-04-06", "2026-07-01"])
laden["window"] = pd.cut(laden["report_utc"], edges, right=False)
print(laden.groupby("window", observed=True)["fuel_coefficient"].agg(["size", "median"]).round(0).to_string())

# the true hull factor, specific fuel consumption and wave height over the same windows
truth = pd.read_csv("data/truth/fleet/truth_reports.csv", parse_dates=["report_utc"])
truth = truth[(truth["vessel"] == "Puffin") & (truth["report_type"] == "NOON")]
truth["window"] = pd.cut(truth["report_utc"], edges, right=False)
print(truth.groupby("window", observed=True)[["F", "sfoc_true", "hs_true"]].mean().round(3).to_string())
