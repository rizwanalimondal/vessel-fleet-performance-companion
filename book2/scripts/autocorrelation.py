import numpy as np

import plots
from calm_days import calm_days

days = calm_days().set_index("report_utc")
baseline = days["level"].rolling("60D", center=True).median()
residual = (days["level"] - baseline).to_numpy()

lags = range(1, 11)
correlations = [np.corrcoef(residual[:-lag], residual[lag:])[0, 1] for lag in lags]
print(len(residual), "days, standard deviation", round(residual.std(ddof=1), 2))
print("lag 1 to 10:", [round(float(c), 2) for c in correlations])

plots.use_style()
fig, (ax,) = plots.figure(rows=1, height_in=2.0)
ax.bar(list(lags), correlations, color="0.45", width=0.6)
ax.axhline(0, color="black", linewidth=0.8)
ax.set_xlabel("Lag (reports)")
ax.set_ylabel("Autocorrelation")
plots.save(fig, "fig_9_1_autocorrelation")
