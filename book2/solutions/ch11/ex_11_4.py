"""Exercise 11.4: an upper CUSUM on MV Puffin's hull statistic."""
import pandas as pd

from alarms import cusum
from monitor import hull_statistic
from scoring import hull_resets

series = hull_statistic("Puffin")
resets = hull_resets("Puffin")
print("resets:", [f"{t:%Y-%m-%d}" for t in resets])
for side in ["lower", "upper"]:
    result = cusum(series["z"].to_numpy(), series["time"], h=7.0, side=side, resets=resets)
    alarms = result[result["alarm"]]
    print(side, [(f"{t:%Y-%m-%d}", f"{o:%Y-%m-%d}") for t, o in zip(alarms["time"], alarms["onset"])])

# mean standardised statistic by quarter, to see where the upper alarms come from
quarterly = series.groupby(series["time"].dt.to_period("Q"))["z"].agg(["count", "mean"]).round(2)
print(quarterly.loc["2024Q2":"2025Q2"].to_string())
