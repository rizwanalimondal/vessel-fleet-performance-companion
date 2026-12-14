import pandas as pd

from hullmodel import fit, hull_terms, model_days, true_terms

days, events = model_days("Skua")
model = fit(days, events)
print(len(days), "days, R-squared", round(model.rsquared, 3),
      ", residual standard deviation", round(100 * model.resid.std(), 2), "per cent")

table = hull_terms(model, events)
table["true"] = true_terms(days, events)
print(table.round(3))
