"""Exercise 9.5: the days needed to detect a change, for three ships."""
import numpy as np
import pandas as pd

from calm_days import calm_days
from uncertainty import lag1

rows = []
for vessel in ["Shearwater", "Albatross", "Gannet"]:
    days = calm_days(vessel).set_index("report_utc")
    residual = days["level"] - days["level"].rolling("60D", center=True).median()
    sigma, rho = residual.std(ddof=1), lag1(residual)
    span_years = 3.5          # the record runs from January 2023 to June 2026
    row = {"vessel": vessel, "days": len(days), "per_year": round(len(days) / span_years),
           "sigma": round(sigma, 2), "rho": round(rho, 2)}
    for change in [2, 5, 10]:
        effective = 2 * (2.8 * sigma / change) ** 2
        needed = effective * (1 + rho) / (1 - rho)
        row[f"{change}%"] = int(np.ceil(needed))
        row[f"{change}% months"] = round(needed / row["per_year"] * 12, 1)
    rows.append(row)
print(pd.DataFrame(rows).set_index("vessel").to_string())
