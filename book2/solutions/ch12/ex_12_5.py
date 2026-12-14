"""Exercise 12.5: the gradient-boosting baselines scored without days outside their training range."""
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from ml_data import FEATURES, monthly_score, shearwater_days


def inside_range(days, baseline):
    inside = pd.Series(True, index=days.index)
    for feature in FEATURES:
        inside &= days[feature].between(baseline[feature].min(), baseline[feature].max())
    return inside


def monthly_score_inside(days, residual_pct, baseline):
    """monthly_score of Listing 12.2 on the days inside the baseline's range of every feature."""
    keep = inside_range(days, baseline)
    return monthly_score(days[keep], residual_pct[keep])


days = shearwater_days()
rows = []
for end in ["2023-07-01", "2024-01-01"]:
    baseline = days[days["report_utc"] < end]
    trees = HistGradientBoostingRegressor(random_state=1, monotonic_cst=[1, -1, -1, -1])
    trees.fit(baseline[FEATURES], baseline["ln_v"])
    residual = 100 * (days["ln_v"] - trees.predict(days[FEATURES]))
    for label, (score, _) in [("all days", monthly_score(days, residual)),
                              ("inside the range", monthly_score_inside(days, residual, baseline))]:
        rows.append({"baseline to": end, "scored on": label,
                     "days": int(inside_range(days, baseline).sum()) if label != "all days" else len(days),
                     **score})
print(pd.DataFrame(rows).round(2).to_string(index=False))
