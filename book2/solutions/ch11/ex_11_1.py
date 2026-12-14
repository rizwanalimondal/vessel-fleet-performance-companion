"""Exercise 11.1: delays and other alarms for thresholds of 4, 5, 6, 7 and 8."""
import pandas as pd

from alarms import false_alarms_per_year
from scoring import score

cache = {}
table = pd.concat([score(h, cache=cache) for h in [4, 5, 6, 7, 8]])
delays = table.pivot(index=["vessel", "statistic"], columns="h", values="delay_days")
others = table.pivot(index=["vessel", "statistic"], columns="h", values="other_alarms")
print("delay to the first alarm in the hidden event (days)")
print(delays.to_string())
print("other alarms in three and a half years")
print(others.to_string())
print("total other alarms a year, five ships:", (others.sum() / 3.5).round(1).to_dict())
print("simulated false alarms a year at rho 0.3:",
      {h: round(float(false_alarms_per_year(h, 0.3)), 2) for h in [4, 5, 6, 7, 8]})
