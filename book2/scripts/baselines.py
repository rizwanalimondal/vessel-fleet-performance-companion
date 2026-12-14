import pandas as pd
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor

import plots
from ml_data import FEATURES, monthly_score, shearwater_days

days = shearwater_days()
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
baseline = days[days["report_utc"] < "2024-01-01"]
outside = pd.Series(False, index=days.index)
for feature in FEATURES:
    outside |= ~days[feature].between(baseline[feature].min(), baseline[feature].max())
print(outside.sum(), "days outside the 2023 range of at least one feature; most in:")
print(days.loc[outside, "report_utc"].dt.to_period("M").value_counts().head(3))
plots.use_style()
fig, (ax,) = plots.figure(rows=1, height_in=2.6)
truth = lines[("2024-01-01", "regression")]["true"]
ax.plot(truth.index, truth, color="black", linewidth=1.5, label="true change")
ax.plot(truth.index, lines[("2024-01-01", "regression")]["model"], color="0.45",
        marker="o", markersize=3, label="regression baseline")
ax.plot(truth.index, lines[("2024-01-01", "gradient boosting")]["model"], color="0.45",
        linestyle="--", marker="s", markersize=3, label="gradient boosting baseline")
ax.set_ylabel("Speed change (%)")
ax.legend(frameon=False, loc="lower left")
plots.save(fig, "fig_12_1_baselines")
