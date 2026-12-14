import pandas as pd

log = pd.read_parquet("data/raw/fleet/logger/shearwater_logger_5min.parquet")
log = log.sort_values("timestamp").reset_index(drop=True)

# the clock: how far the first record of each month lies from the five-minute grid
month = log["timestamp"].dt.to_period("M")
first = log.groupby(month)["timestamp"].first()
offset_s = (first - first.dt.floor("5min")).dt.total_seconds()
print(offset_s[offset_s > 0])

# gaps: more than ten minutes between consecutive records
step = log["timestamp"].diff()
gaps = log.loc[step > pd.Timedelta("10min"), "timestamp"]
print(pd.DataFrame({"resumed": gaps, "hours_lost": (step[gaps.index].dt.total_seconds() / 3600).round(1)}))

# a frozen speed log: an hour or more of identical speeds through the water while the GPS speed changes
run = (log["stw_kn"] != log["stw_kn"].shift()).cumsum()
length = log.groupby(run)["stw_kn"].transform("size")
moving = log.groupby(run)["sog_kn"].transform("std") > 0.05
frozen = log[(length >= 12) & moving]
print(frozen["timestamp"].min(), frozen["timestamp"].max(), len(frozen))

# torque dropouts: no shaft power while the shaft turns
dropout = log["shaft_power_kw"].isna() & (log["rpm"] > 20)
print(dropout.sum(), "samples without shaft power")
