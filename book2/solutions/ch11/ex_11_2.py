"""Exercise 11.2: the log and torque statistics on every ship that has the sensor, h = 7."""
import numpy as np
import pandas as pd

from alarms import cusum
from monitor import _result, _sea_days, log_statistic, torque_statistic
from uncertainty import lag1

ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv")
ships = ships[ships["vessel"] != "Razorbill"]           # no reports in the companion data
hidden = pd.read_csv("data/truth/fleet/hidden_events.csv", parse_dates=["start", "end"])
fault_of = {"log": "log_fault", "torque": "torque_zero"}

watch = [(vessel, "log", log_statistic, "lower") for vessel in ships["vessel"]]
watch += [(vessel, "torque", torque_statistic, "upper")
          for vessel in ships.loc[ships["shaft_power_meter"] == "yes", "vessel"]]
rows, alarms_listed = [], []
for vessel, name, statistic, side in watch:
    series = statistic(vessel)
    result = cusum(series["z"].to_numpy(), series["time"], h=7.0, side=side)
    alarms = result[result["alarm"]]
    fault = hidden[(hidden["vessel"] == vessel) & (hidden["event"] == fault_of[name])]
    rows.append({"vessel": vessel, "statistic": name, "rho": round(lag1(series["z"]), 2),
                 "hidden fault": "yes" if len(fault) else "", "alarms": len(alarms)})
    if not len(fault):
        alarms_listed += [(vessel, name, f"{t:%Y-%m-%d}", f"{o:%Y-%m-%d}")
                          for t, o in zip(alarms["time"], alarms["onset"])]
print(pd.DataFrame(rows).to_string(index=False))
print(pd.DataFrame(alarms_listed, columns=["vessel", "statistic", "alarm", "onset"]).to_string(index=False))

# the torque statistic without the conversion to 42.7 MJ/kg, against the statistic of monitor.py

print("torque statistic: correlation of the unconverted ratio with LCV, and alarms without and with the conversion")
for vessel in ships.loc[ships["shaft_power_meter"] == "yes", "vessel"]:
    days = _sea_days(vessel)
    raw = np.log(days["shaft_power_kw"] / (days["me_foc_mt"] / days["steaming_hours"]))
    corrected = raw - np.log(days["lcv_mj_kg"] / 42.7)
    counts = []
    for values in [raw, corrected]:
        series = _result(days["report_utc"], values)
        counts.append(int(cusum(series["z"].to_numpy(), series["time"], h=7.0, side="upper")["alarm"].sum()))
    print(f"{vessel:10} correlation {raw.corr(days['lcv_mj_kg']):.2f}, sd {raw.std():.4f} -> "
          f"{corrected.std():.4f}, alarms {counts[0]} -> {counts[1]}")
