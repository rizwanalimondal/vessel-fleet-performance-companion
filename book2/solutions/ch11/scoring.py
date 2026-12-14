"""Listing 11.7 as a function of the threshold and the ships watched, for the exercises."""
import pandas as pd

from alarms import cusum
from monitor import hull_statistic, log_statistic, torque_statistic

HIDDEN = pd.read_csv("data/truth/fleet/hidden_events.csv", parse_dates=["start", "end"])
LOG = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
HULL = ["DRYDOCK_RECOAT", "UW_HULL_CLEAN"]
WATCH = [("Albatross", "hull", hull_statistic, "lower"),
         ("Puffin", "hull", hull_statistic, "lower"),
         ("Skua", "hull", hull_statistic, "lower"),
         ("Kittiwake", "log", log_statistic, "lower"),
         ("Gannet", "torque", torque_statistic, "upper")]


def hull_resets(vessel):
    return LOG.loc[(LOG["vessel"] == vessel) & LOG["event_type"].isin(HULL), "event_date"]


def score(h, watch=WATCH, cache=None):
    """One row for each ship watched: delay to the first alarm in its hidden event, and other alarms."""
    rows = []
    for vessel, name, statistic, side in watch:
        key = (vessel, name)
        if cache is not None and key in cache:
            series = cache[key]
        else:
            series = statistic(vessel)
            if cache is not None:
                cache[key] = series
        result = cusum(series["z"].to_numpy(), series["time"], h=h, side=side,
                       resets=hull_resets(vessel) if name == "hull" else ())
        alarms = result[result["alarm"]]
        events = HIDDEN[HIDDEN["vessel"] == vessel]
        inside = pd.Series(False, index=alarms.index)
        for _, event in events.iterrows():
            inside |= alarms["time"].between(event["start"], event["end"] + pd.Timedelta(days=30))
        first = alarms[inside].head(1)
        start = events["start"].min() if len(events) else pd.NaT
        rows.append({"vessel": vessel, "statistic": name, "h": h,
                     "delay_days": (first["time"].iloc[0] - start).days if len(first) else None,
                     "other_alarms": int((~inside).sum())})
    return pd.DataFrame(rows)
