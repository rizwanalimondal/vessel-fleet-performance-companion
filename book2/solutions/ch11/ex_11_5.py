"""Exercise 11.5: an engine statistic from fuel and shaft speed, for MV Puffin."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from alarms import cusum, false_alarms_per_year, standardise
from monitor import REFERENCE_END, _sea_days, hull_statistic
from scoring import hull_resets
from uncertainty import lag1
from weather import period_weather

days = _sea_days("Puffin")
days = days.merge(period_weather("Puffin", days), on="report_id")
days["ln_fuel"] = np.log(days["me_foc_mt"] / days["steaming_hours"] * days["lcv_mj_kg"] / 42.7)
days["ln_rpm"] = np.log(days["rpm"])
days["ln_v"] = np.log(days["speed_og_kn"] - days["current_kn"])
days["ln_draught"] = np.log((days["draft_fwd_m"] + days["draft_aft_m"]) / 2)
days = days.dropna(subset=["ln_fuel", "ln_rpm", "ln_v", "ln_draught"]).reset_index(drop=True)
before = days["report_utc"] < pd.Timestamp(REFERENCE_END)

slip = smf.ols("ln_rpm ~ ln_v", data=days[before]).fit()
print(f"shaft speed on ground speed less current: exponent {slip.params['ln_v']:.2f}, "
      f"R-squared {slip.rsquared:.3f}, residual sd {100 * slip.resid.std():.2f} per cent")
for formula in ["ln_fuel ~ ln_rpm", "ln_fuel ~ ln_rpm + ln_draught + hs_head + wind_head_kn"]:
    law = smf.ols(formula, data=days[before]).fit()
    print(f"{formula}: exponent {law.params['ln_rpm']:.2f}, residual sd {100 * law.resid.std():.2f} per cent")

residual = 100 * (days["ln_fuel"] - law.predict(days))
z = standardise(residual, residual[before])
rho = lag1(z)
print(f"engine statistic: lag-one autocorrelation {rho:.2f}; simulated false alarms a year:",
      {h: round(float(false_alarms_per_year(h, rho)), 2) for h in [7, 10, 14]})

start, window_end = pd.Timestamp("2024-06-10"), pd.Timestamp("2024-10-25")
hull = hull_statistic("Puffin")
for name, values, times, side, h in [("engine", z.to_numpy(), days["report_utc"], "upper", 7.0),
                                     ("engine", z.to_numpy(), days["report_utc"], "upper", 14.0),
                                     ("hull", hull["z"].to_numpy(), hull["time"], "lower", 7.0)]:
    result = cusum(values, times.reset_index(drop=True), h=h, side=side, resets=hull_resets("Puffin"))
    alarms = result[result["alarm"]]
    inside = alarms["time"].between(start, window_end)
    first = alarms[inside].head(1)
    found = (f"first alarm {first['time'].iloc[0]:%Y-%m-%d}, delay {(first['time'].iloc[0] - start).days} days, "
             f"onset {first['onset'].iloc[0]:%Y-%m-%d}" if len(first) else "no alarm in the fault")
    print(f"{name}, h = {h:g}: {found}, other alarms {int((~inside).sum())}")
