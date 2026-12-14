"""The trends in status.csv against the true speed loss of the same calm days."""
import numpy as np
import pandas as pd

from hull_monthly import calm_sea_days
from trend import last_hull_event

status = pd.read_csv("results/report/status.csv").set_index("vessel")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv", usecols=["report_id", "speed_loss_true_pct"])
rows = []
for vessel, s in status.dropna(subset=["trend_pts_month"]).iterrows():
    event = last_hull_event(vessel, pd.Timestamp("2026-07-01"))
    days = calm_sea_days(vessel).merge(truth, on="report_id")
    days = days[(days["report_utc"] > event["event_date"]) & (days["report_utc"] < "2026-07-01")]
    months = (days["report_utc"] - event["event_date"]).dt.days / 30.44
    true = np.polyfit(months, days["speed_loss_true_pct"], 1)[0]
    rows.append({"vessel": vessel, "low": s["trend_low"], "estimate": s["trend_pts_month"], "high": s["trend_high"],
                 "true": round(true, 2), "inside": s["trend_low"] <= true <= s["trend_high"],
                 "power": s["power_source"]})
print(pd.DataFrame(rows).to_string(index=False))
