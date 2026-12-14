"""Exercise 12.6: the speed that the model of Listing 12.1, trained on all days, predicts over time."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

import plots
from ml_data import FEATURES, shearwater_days

days = shearwater_days()
columns = FEATURES + ["months"]
model = HistGradientBoostingRegressor(random_state=1).fit(days[columns], days["ln_v"])

# one fixed day: median power and displacement, calm weather; only the time changes
grid = pd.DataFrame({"months": np.arange(0, days["months"].max() + 0.25, 0.25)})
for feature in FEATURES:
    grid[feature] = days[feature].median() if feature in ["ln_power", "ln_disp"] else 0.0
grid["time"] = pd.Timestamp("2023-01-01") + pd.to_timedelta(grid["months"] * 30.44, unit="D")
grid["predicted_pct"] = 100 * model.predict(grid[columns])
grid["predicted_pct"] -= grid["predicted_pct"].iloc[:48].mean()          # relative to 2023

truth = days.set_index("report_utc")["speed_loss_true_pct"].resample("MS").mean().dropna()
truth -= truth.iloc[:12].mean()
on_truth = np.interp((grid["time"] - pd.Timestamp("2023-01-01")).dt.days, (truth.index - pd.Timestamp("2023-01-01")).days, truth)
print(f"correlation with the true change {np.corrcoef(grid['predicted_pct'], on_truth)[0, 1]:.2f}, "
      f"spread {grid['predicted_pct'].std():.2f} against {np.std(on_truth, ddof=1):.2f}")
steps = grid["predicted_pct"].diff().abs()
print("largest steps of the predicted curve:")
largest = grid.loc[steps.nlargest(4).index]
for _, row in largest.sort_values("time").iterrows():
    print(f"  {row['time']:%Y-%m-%d}: {row['predicted_pct']:+.2f} per cent, step {steps[row.name]:.2f}")

plots.use_style()
fig, (ax,) = plots.figure(rows=1, height_in=2.4)
ax.plot(truth.index, truth, color="black", linewidth=1.5, label="true change")
ax.plot(grid["time"], grid["predicted_pct"], color="0.45", linestyle="--",
        label="gradient boosting, fixed conditions")
ax.set_ylabel("Speed change (%)")
ax.legend(frameon=False, loc="lower left")
plots.save(fig, "ex_12_6_learnt_history")
