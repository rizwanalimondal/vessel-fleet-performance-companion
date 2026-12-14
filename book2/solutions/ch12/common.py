"""The days of Chapter 12 for any ship with a torque meter."""
import numpy as np
import pandas as pd

from hullmodel import model_days


def ship_days(vessel):
    days, events = model_days(vessel)
    days = days[days["shaft_power_kw"] > 0].copy()
    days["ln_power"] = np.log(days["shaft_power_kw"])
    truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "speed_loss_true_pct"]]
    days = days.merge(truth, on="report_id", validate="one_to_one")
    return days.sort_values("report_utc").reset_index(drop=True)
