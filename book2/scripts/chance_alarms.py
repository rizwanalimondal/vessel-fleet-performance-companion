import numpy as np

rng = np.random.default_rng(11)
ships, days, years = 8, 180, 1000

z = rng.normal(size=(years, ships * days))
alarms_per_year = (z < -2).sum(axis=1)
print(f"mean {alarms_per_year.mean():.1f} alarms a year, "
      f"5th to 95th percentile {np.percentile(alarms_per_year, 5):.0f} to {np.percentile(alarms_per_year, 95):.0f}")
