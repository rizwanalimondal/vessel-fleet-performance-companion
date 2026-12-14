import numpy as np
import pandas as pd

import plots
from hullmodel import fit, model_days

days, events = model_days("Skua")
model = fit(days, events)
days["residual_pct"] = 100 * model.resid
days["fitted_v_kn"] = np.exp(model.fittedvalues)

monthly = days.set_index("report_utc")["residual_pct"].resample("MS").agg(["mean", "count"])
log = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
log = log[log["vessel"] == "Skua"]
log = log.assign(label=log["event_type"].map({"UW_HULL_CLEAN": "Hull cleaning",
                                              "DRYDOCK_RECOAT": "Dry dock"}))

plots.use_style()
fig, (top, bottom) = plots.figure(rows=2, height_in=2.1, sharex=False)
top.plot(monthly.index, monthly["mean"], marker="o", markersize=3, color="black")
top.axhline(0, color="0.5", linewidth=0.8)
top.set_ylabel("Mean residual (%)")
plots.mark_events(top, log, label_column="label")
bottom.plot(days["fitted_v_kn"], days["residual_pct"], linestyle="none", marker="o",
            markersize=2, color="0.45")
bottom.axhline(0, color="black", linewidth=0.8)
bottom.set_xlabel("Fitted speed (kn)")
bottom.set_ylabel("Residual (%)")
plots.save(fig, "fig_10_1_skua_residuals")

bands = pd.cut(days["fitted_v_kn"], [10, 11.5, 12, 12.5, 13, 15])
print(days.groupby(bands, observed=True)["residual_pct"].agg(["count", "mean"]).round(2))
