"""Exercise 12.4: the baselines of Listing 12.4 for MT Albatross and its propeller damage."""
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor

from common import ship_days
from ml_data import FEATURES, monthly_score

days = ship_days("Albatross")
rows, lines = [], {}
for end in ["2023-07-01", "2024-01-01"]:
    baseline = days[days["report_utc"] < end]
    regression = smf.ols("ln_v ~ " + " + ".join(FEATURES), data=baseline).fit()
    trees = HistGradientBoostingRegressor(random_state=1, monotonic_cst=[1, -1, -1, -1])
    trees.fit(baseline[FEATURES], baseline["ln_v"])
    for name, predicted in [("regression", regression.predict(days)),
                            ("gradient boosting", trees.predict(days[FEATURES]))]:
        score, monthly = monthly_score(days, 100 * (days["ln_v"] - predicted))
        rows.append({"baseline to": end, "model": name, "days": len(baseline), **score})
        lines[(end, name)] = monthly
print(pd.DataFrame(rows).round(2).to_string(index=False))

# monthly residuals of the 2023 baselines around the damage (7 November 2024) and the dry dock (19 April 2025)
table = pd.DataFrame({"true": lines[("2024-01-01", "regression")]["true"],
                      "regression": lines[("2024-01-01", "regression")]["model"],
                      "gradient boosting": lines[("2024-01-01", "gradient boosting")]["model"]})
print(table.loc["2024-07":"2025-07"].round(2).to_string())
for name in ["true", "regression", "gradient boosting"]:
    before = table.loc["2024-07":"2024-10", name].mean()
    during = table.loc["2024-12":"2025-03", name].mean()
    print(f"{name:18} step from Jul-Oct 2024 to Dec 2024-Mar 2025: {during - before:+.2f} per cent")
