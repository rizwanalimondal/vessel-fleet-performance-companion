"""Exercise 12.3: baselines trained on 2023 and 2024, scored on 2025 and 2026 only."""
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor

from ml_data import FEATURES, monthly_score, shearwater_days

days = shearwater_days()
later = days[days["report_utc"] >= "2025-01-01"].reset_index(drop=True)
rows = []
for end in ["2024-01-01", "2025-01-01"]:
    baseline = days[days["report_utc"] < end]
    regression = smf.ols("ln_v ~ " + " + ".join(FEATURES), data=baseline).fit()
    trees = HistGradientBoostingRegressor(random_state=1, monotonic_cst=[1, -1, -1, -1])
    trees.fit(baseline[FEATURES], baseline["ln_v"])
    for name, predicted in [("regression", regression.predict(later)),
                            ("gradient boosting", trees.predict(later[FEATURES]))]:
        score, _ = monthly_score(later, 100 * (later["ln_v"] - predicted))
        rows.append({"baseline to": end, "model": name, "days": len(baseline), **score})
print(len(later), "days scored, January 2025 to June 2026")
print(pd.DataFrame(rows).round(2).to_string(index=False))
