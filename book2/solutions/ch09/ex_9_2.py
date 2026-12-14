"""Exercise 9.2: Listing 9.8 for MV Shearwater's underwater cleaning of 19 March 2024."""
import numpy as np
import pandas as pd

from calm_days import calm_days
from uncertainty import bootstrap_difference, difference, lag1, minimum_detectable_change

days = calm_days()
record = days.set_index("report_utc")["level"]
r_record = lag1(record - record.rolling("60D", center=True).median())

offset = (days["report_utc"] - pd.Timestamp("2024-03-19")).dt.days
before = days.loc[offset.between(-60, -1), "level"].to_numpy()
after = days.loc[offset.between(1, 60), "level"].to_numpy()
print(f"{len(before)} days before, {len(after)} after; lag-one autocorrelation: record {r_record:.2f}, "
      f"before {lag1(before):.2f}, after {lag1(after):.2f}")

for label, r in [("independent", 0), ("r from window", None), ("r from record", r_record)]:
    change, se, (low, high) = difference(before, after, r=r)
    print(f"{label:15} change {change:5.1f}  se {se:.2f}  interval {low:5.1f} to {high:5.1f}  "
          f"detectable {minimum_detectable_change(se):.1f}")
low, high = bootstrap_difference(before, after)
print(f"{'block bootstrap':15} interval {low:5.1f} to {high:5.1f}")
print(f"true change {100 * np.log(1.135 / 1.061):.1f}")
