"""MV Shearwater's speed loss against the model test throughout, and against the version in effect."""
import pandas as pd

from calm_days import calm_days
from reference import load_curves, power_at_displacement, reference_speed, version_for

curves = load_curves()
days = calm_days()
days["power_at_ref"] = power_at_displacement(days, "Shearwater", 92328.0)
days["version"] = [version_for(curves, "Shearwater", "LADEN", t) for t in days["report_utc"]]
for version in ["v1", "v2"]:
    speed = reference_speed(curves, "Shearwater", "LADEN", version, days["power_at_ref"])
    days[f"loss_{version}"] = 100 * (days["stw_kn"] / speed - 1)
days["loss_in_effect"] = days["loss_v1"].where(days["version"] == "v1", days["loss_v2"])

truth = pd.read_csv("data/truth/fleet/truth_reports.csv", usecols=["report_id", "speed_loss_true_pct"])
days = days.merge(truth, on="report_id", validate="one_to_one")
quarterly = days.set_index("report_utc").resample("QS")[
    ["loss_v1", "loss_in_effect", "speed_loss_true_pct"]].mean().round(1)
quarterly.index = quarterly.index.to_period("Q")
print(quarterly.loc["2024Q3":].to_string())
days[["report_id", "report_utc", "version", "loss_in_effect"]].to_csv("results/speed_loss.csv", index=False)
