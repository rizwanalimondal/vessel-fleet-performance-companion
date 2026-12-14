import numpy as np
import pandas as pd

from calm_days import calm_days

days = calm_days()
offset = (days["report_utc"] - pd.Timestamp("2025-04-02")).dt.days
before = days.loc[offset.between(-60, -1), "level"].to_numpy()
after = days.loc[offset.between(1, 60), "level"].to_numpy()

change = after.mean() - before.mean()
se = np.sqrt(before.var(ddof=1) / len(before) + after.var(ddof=1) / len(after))
print(f"{len(before)} days before, {len(after)} after: change {change:.1f} per cent, "
      f"standard error {se:.2f}, interval {change - 1.96 * se:.1f} to {change + 1.96 * se:.1f}")
