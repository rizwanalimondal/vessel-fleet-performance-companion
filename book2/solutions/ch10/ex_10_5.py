"""Exercise 10.5: MT Skua's idle period at anchor in May and June 2024 as an indicator."""
import pandas as pd

from hullmodel import fit, hull_terms, model_days, true_terms

days, events = model_days("Skua")
days["idle_202406"] = (days["report_utc"] >= "2024-06-03").astype(int)
with_idle = sorted(events + ["idle_202406"], key=lambda name: name[-6:])
table = hull_terms(fit(days, with_idle), with_idle)
table["true"] = true_terms(days, with_idle)
print(table.round(3).to_string())

# without being told: monthly mean residuals of the model of Listing 10.6 around the event
days["residual_pct"] = 100 * fit(days, events).resid
monthly = days.set_index("report_utc")["residual_pct"].resample("MS").agg(["count", "mean"])
print(monthly.loc["2024-02":"2024-10"].round(2).to_string())
print("standard deviation of monthly means:", round(monthly["mean"].std(), 2))
