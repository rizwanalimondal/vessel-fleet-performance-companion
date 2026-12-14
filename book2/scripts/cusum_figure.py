import pandas as pd

import plots
from alarms import cusum
from monitor import hull_statistic, log_statistic

hidden = pd.read_csv("data/truth/fleet/hidden_events.csv", parse_dates=["start", "end"])
log = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
hull_events = log.loc[(log["vessel"] == "Puffin")
                      & log["event_type"].isin(["DRYDOCK_RECOAT", "UW_HULL_CLEAN"]), "event_date"]
cases = [("Puffin", hull_statistic, "MV Puffin: hull statistic", hull_events),
         ("Kittiwake", log_statistic, "MV Kittiwake: speed log statistic", [])]

plots.use_style()
fig, axes = plots.figure(rows=2, height_in=2.0, sharex=True)
for ax, (vessel, statistic, title, resets) in zip(axes, cases):
    series = statistic(vessel)
    result = cusum(series["z"].to_numpy(), series["time"], h=7.0, side="lower", resets=resets)
    event = hidden[hidden["vessel"] == vessel].iloc[0]
    ax.axvspan(event["start"], event["end"], color="0.88")
    ax.plot(result["time"], result["cusum"], color="black")
    ax.axhline(7.0, color="0.45", linestyle="--", linewidth=0.8)
    alarms = result[result["alarm"]]
    ax.plot(alarms["time"], [7.0] * len(alarms), linestyle="none", marker="v", color="black")
    ax.set_title(title, loc="left")
    ax.set_ylabel("CUSUM")
plots.save(fig, "fig_11_1_cusum")
