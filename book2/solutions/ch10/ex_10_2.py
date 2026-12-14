"""Exercise 10.2: the hull model for MT Tern and MV Puffin, against the truth file."""
import pandas as pd

from hullmodel import fit, hull_terms, model_days, true_terms

for vessel in ["Tern", "Puffin"]:
    days, events = model_days(vessel)
    model = fit(days, events)
    table = hull_terms(model, events)
    table["true"] = true_terms(days, events)
    print(f"{vessel}: {len(days)} days, R-squared {model.rsquared:.3f}, events {events}")
    print(table.round(3).to_string())

# MV Puffin: residuals during the fault of the fuel valves, from the model without it
days, events = model_days("Puffin")
days["residual_pct"] = 100 * fit(days, events).resid
fault = days["report_utc"].between("2024-06-10", "2024-09-25")
print(f"Puffin mean residual: {days.loc[fault, 'residual_pct'].mean():+.2f} per cent during the fault "
      f"({fault.sum()} days), {days.loc[~fault, 'residual_pct'].mean():+.2f} otherwise")
days["sfoc_fault"] = fault.astype(int)
table = hull_terms(fit(days, events + ["sfoc_fault"]), events + ["sfoc_fault"])
table["true"] = true_terms(days, events)
print("Puffin with an indicator for the fault:")
print(table.round(3).to_string())
