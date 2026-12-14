"""MV Shearwater's post-docking baseline, added to the reference file as version 2."""
import pandas as pd

from calm_days import calm_days
from reference import CURVES, load_curves, power_at_displacement, reference_speed

curves = load_curves()
v1 = curves[(curves["vessel"] == "Shearwater") & (curves["condition"] == "LADEN") & (curves["version"] == "v1")]

days = calm_days()
after = days[(days["report_utc"] >= "2025-04-03") & (days["report_utc"] < "2025-07-01")]
power = power_at_displacement(after, "Shearwater", v1["displacement_t"].iloc[0])
ratio = (after["stw_kn"] / reference_speed(curves, "Shearwater", "LADEN", "v1", power)).median()
print(f"{len(after)} days from {after['report_utc'].min():%d %b %Y}; speed {ratio:.4f} times version 1")

v2 = v1.assign(version="v2", effective_from=pd.Timestamp("2025-04-03"), source="post_docking_2025",
               speed_kn=(v1["speed_kn"] * ratio).round(2))
curves = pd.concat([curves[curves["version"] != "v2"], v2], ignore_index=True)
curves.to_csv(CURVES, index=False, date_format="%Y-%m-%d")
