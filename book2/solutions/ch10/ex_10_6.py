"""Exercise 10.6: baseline models for MT Tern trained on 4, 8 and 12 months."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from hullmodel import model_days

days, events = model_days("Tern")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "speed_loss_true_pct"]]
days = days.merge(truth, on="report_id", validate="one_to_one")
start = days["report_utc"].min()
print("first day", f"{start:%Y-%m-%d}")

rows = []
for months in [4, 8, 12]:
    end = start + pd.DateOffset(months=months)
    training = days[days["report_utc"] < end]
    baseline = smf.ols("ln_v ~ ln_foc + ln_disp + hs_head + wind_head_kn", data=training).fit()
    change = 100 * (days["ln_v"] - baseline.predict(days))
    true = days["speed_loss_true_pct"] - training["speed_loss_true_pct"].mean()
    later = days["report_utc"] >= end
    both = pd.DataFrame({"change": change, "true": true})
    every = both.groupby(days["report_utc"].dt.to_period("Q")).mean()
    quarterly = both[later].groupby(days.loc[later, "report_utc"].dt.to_period("Q")).mean()
    rows.append({"months": months, "training days": len(training),
                 "speed range kn": f"{np.exp(training['ln_v']).quantile(0.05):.1f} to "
                                   f"{np.exp(training['ln_v']).quantile(0.95):.1f}",
                 "exponent": round(1 / baseline.params["ln_foc"], 2),
                 "all quarters": round(float((every["change"] - every["true"]).abs().mean()), 2),
                 "later quarters": round(float((quarterly["change"] - quarterly["true"]).abs().mean()), 2),
                 "quarters": len(quarterly)})
print(pd.DataFrame(rows).to_string(index=False))
