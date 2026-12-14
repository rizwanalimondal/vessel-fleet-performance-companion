import pandas as pd

from alarms import cusum
from monitor import hull_statistic, log_statistic, torque_statistic

hidden = pd.read_csv("data/truth/fleet/hidden_events.csv", parse_dates=["start", "end"])
log = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
HULL = ["DRYDOCK_RECOAT", "UW_HULL_CLEAN"]

watch = [("Albatross", "hull", hull_statistic, "lower"),
         ("Puffin", "hull", hull_statistic, "lower"),
         ("Skua", "hull", hull_statistic, "lower"),
         ("Kittiwake", "log", log_statistic, "lower"),
         ("Gannet", "torque", torque_statistic, "upper")]

rows = []
for vessel, name, statistic, side in watch:
    series = statistic(vessel)
    resets = log.loc[(log["vessel"] == vessel) & log["event_type"].isin(HULL), "event_date"]
    result = cusum(series["z"].to_numpy(), series["time"], h=7.0, side=side,
                   resets=resets if name == "hull" else ())
    alarms = result[result["alarm"]]
    event = hidden[hidden["vessel"] == vessel].iloc[0]
    inside = alarms["time"].between(event["start"], event["end"] + pd.Timedelta(days=30))
    first = alarms[inside].head(1)
    rows.append({"vessel": vessel, "statistic": name, "event": event["event"],
                 "start": event["start"].date(),
                 "first_alarm": first["time"].dt.date.iloc[0] if len(first) else None,
                 "delay_days": (first["time"].iloc[0] - event["start"]).days if len(first) else None,
                 "dated_onset": first["onset"].dt.date.iloc[0] if len(first) else None,
                 "other_alarms": int((~inside).sum()),
                 "years": round((series["time"].max() - series["time"].min()).days / 365.25, 1)})
print(pd.DataFrame(rows).to_string(index=False))
