"""Exercise 14.5: a fitted slope against the model test, and a version 2 made from six months."""
import numpy as np
import pandas as pd

from calm_days import calm_days
from reference import load_curves, power_at_displacement, reference_speed

curves = load_curves()
v1 = curves[(curves["vessel"] == "Shearwater") & (curves["condition"] == "LADEN") & (curves["version"] == "v1")]
displacement = v1["displacement_t"].iloc[0]
days = calm_days()
days["power_at_ref"] = power_at_displacement(days, "Shearwater", displacement)

# the slope of ln speed on ln power over the 35 days of Listing 14.6
after = days[(days["report_utc"] >= "2025-04-03") & (days["report_utc"] < "2025-07-01")]
slope, intercept = np.polyfit(np.log(after["power_at_ref"]), np.log(after["stw_kn"]), 1)
print(f"{len(after)} days, speeds {after['stw_kn'].min():.1f} to {after['stw_kn'].max():.1f} kn; "
      f"fitted exponent of power on speed {1 / slope:.2f}")
model_test = v1.set_index("speed_kn")["power_kw"]
local = np.diff(np.log(model_test.to_numpy())) / np.diff(np.log(model_test.index.to_numpy()))
print(f"model test exponent between its points: {local.min():.2f} to {local.max():.2f}")
for speed in [10.0, 16.0]:
    fitted_power = np.exp((np.log(speed) - intercept) / slope)
    print(f"{speed:.0f} kn: model test {model_test[speed]:,.0f} kW, fitted curve {fitted_power:,.0f} kW, "
          f"{100 * (fitted_power / model_test[speed] - 1):+.0f} per cent")

# version 2 from three months and from six months, and the speed loss of 2026Q2 against each
truth = pd.read_csv("data/truth/fleet/truth_reports.csv", usecols=["report_id", "speed_loss_true_pct"])
q2 = days[days["report_utc"].between("2026-04-01", "2026-06-30 23:59")].merge(truth, on="report_id")
for months in [3, 6]:
    window = days[(days["report_utc"] >= "2025-04-03")
                  & (days["report_utc"] < pd.Timestamp("2025-04-03") + pd.DateOffset(months=months))]
    ratio = (window["stw_kn"] / reference_speed(curves, "Shearwater", "LADEN", "v1", window["power_at_ref"])).median()
    v2_speed = ratio * reference_speed(curves, "Shearwater", "LADEN", "v1", q2["power_at_ref"])
    loss = 100 * (q2["stw_kn"] / v2_speed - 1)
    print(f"version 2 from {months} months ({len(window)} days): ratio {ratio:.4f}, "
          f"2026Q2 loss {loss.mean():.1f} per cent")
print(f"2026Q2 true loss {q2['speed_loss_true_pct'].mean():.1f} per cent, {len(q2)} days")
