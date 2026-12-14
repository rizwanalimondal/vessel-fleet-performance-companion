import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from hullmodel import model_days

days, events = model_days("Skua")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "speed_loss_true_pct"]]
days = days.merge(truth, on="report_id", validate="one_to_one")

training = days[days["report_utc"] < "2023-09-01"]
baseline = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head_kn", data=training).fit()
print(len(training), "training days, exponent", round(1 / baseline.params["ln_foc"], 2))

days["change_pct"] = 100 * (days["ln_v"] - baseline.predict(days))
days["true_pct"] = days["speed_loss_true_pct"] - training["speed_loss_true_pct"].mean()
quarterly = days.groupby(days["report_utc"].dt.to_period("Q"))[["change_pct", "true_pct"]].mean()
print(quarterly.round(2))
print("mean absolute difference", round(float(np.abs(quarterly["change_pct"] - quarterly["true_pct"]).mean()), 2))
