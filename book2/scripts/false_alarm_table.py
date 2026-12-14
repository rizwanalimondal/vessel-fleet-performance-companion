import pandas as pd

from alarms import false_alarms_per_year

table = pd.DataFrame({f"h = {h}": [false_alarms_per_year(h, rho) for rho in [0.0, 0.15, 0.3, 0.5]]
                      for h in [4, 5, 6, 7, 8]},
                     index=pd.Index([0.0, 0.15, 0.3, 0.5], name="rho"))
print(table.round(2))
