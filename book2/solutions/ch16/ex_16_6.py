"""Exercise 16.6: MT Skua's trend, and MT Tern's, with the true shaft power of the truth file in place of fuel and SFOC."""
import numpy as np
import pandas as pd

import hull_monthly
from trend import last_hull_event, trend_since

AS_OF = pd.Timestamp("2026-07-01")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv",
                    usecols=["report_id", "p_true", "speed_loss_true_pct", "hs_true"])
from_fuel = hull_monthly.shaft_power


def true_power(days, vessel):
    """A torque meter that reads the truth: the generator's shaft power for each report."""
    power = days[["report_id"]].merge(truth, on="report_id", how="left")["p_true"].to_numpy()
    return pd.Series(power, index=days.index), "true power (simulated torque meter)"


for vessel, label, method in [("Skua", "fuel and shop-test SFOC", from_fuel), ("Skua", "true shaft power", true_power),
                              ("Tern", "fuel and shop-test SFOC", from_fuel), ("Tern", "true shaft power", true_power)]:
    event = last_hull_event(vessel, AS_OF)
    hull_monthly.shaft_power = method
    days = hull_monthly.calm_sea_days(vessel)
    days = days[days["report_utc"] < AS_OF]
    t = trend_since(days, event["event_date"])
    after = days[days["report_utc"] > event["event_date"]].merge(
        truth[["report_id", "speed_loss_true_pct", "hs_true"]], on="report_id")
    months = (after["report_utc"] - event["event_date"]).dt.days / 30.44
    print(f"{vessel:5} {label:24} {t['slope']:+.3f} points a month, interval {t['low']:+.3f} to {t['high']:+.3f}, "
          f"width {t['high'] - t['low']:.3f}; {t['days']} days; daily sd {after['speed_loss_pct'].std():.2f}; "
          f"true {np.polyfit(months, after['speed_loss_true_pct'], 1)[0]:+.3f}; "
          f"true wave height on these days {np.polyfit(months, after['hs_true'], 1)[0]:+.3f} m a month")
hull_monthly.shaft_power = from_fuel
