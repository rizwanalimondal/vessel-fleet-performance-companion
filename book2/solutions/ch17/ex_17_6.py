"""Exercise 17.6: MV Razorbill's speed log bias month by month, and a test for a change during the year."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from hull_monthly import calm_sea_days
from uncertainty import lag1, se_mean

days = calm_sea_days("Razorbill")
days["bias_kn"] = days["speed_tw_kn"] - days["stw_kn"]          # log against ground speed less current
days = days.dropna(subset=["bias_kn"])
r = lag1(days["bias_kn"])
truth = pd.read_csv("data/truth/fleet/truth_reports.csv", usecols=["report_id", "log_bias"])
days = days.merge(truth, on="report_id")

rows = []
for month, group in days.groupby(days["report_utc"].dt.to_period("M")):
    se = se_mean(group["bias_kn"], r) if len(group) > 1 else np.nan
    rows.append({"month": str(month), "days": len(group), "bias_kn": group["bias_kn"].mean(),
                 "low": group["bias_kn"].mean() - 1.96 * se, "high": group["bias_kn"].mean() + 1.96 * se,
                 "true_kn": group["log_bias"].mean()})
print(f"lag-one autocorrelation {r:.2f}")
print(pd.DataFrame(rows).round(3).to_string(index=False))

months = (days["report_utc"] - days["report_utc"].min()).dt.days / 30.44
for column, label in [("bias_kn", "measured"), ("log_bias", "true")]:
    fit = sm.OLS(days[column].to_numpy(), sm.add_constant(months.to_numpy())).fit(
        cov_type="HAC", cov_kwds={"maxlags": 7})
    print(f"{label:8} trend {fit.params[1]:+.4f} kn a month, interval {fit.conf_int()[1][0]:+.4f} "
          f"to {fit.conf_int()[1][1]:+.4f}")
halves = days["report_utc"] < pd.Timestamp("2026-01-01")
first, second = days.loc[halves, "bias_kn"], days.loc[~halves, "bias_kn"]
difference = second.mean() - first.mean()
se = np.hypot(se_mean(first, r), se_mean(second, r))
print(f"second half less first: {difference:+.3f} kn, interval {difference - 1.96 * se:+.3f} to "
      f"{difference + 1.96 * se:+.3f}; true {days.loc[~halves, 'log_bias'].mean() - days.loc[halves, 'log_bias'].mean():+.3f}")
