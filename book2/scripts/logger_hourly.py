import pandas as pd

log = pd.read_parquet("data/raw/fleet/logger/shearwater_logger_5min.parquet")
log = log.set_index("timestamp")
print(log.index.min(), log.index.max(), len(log))

hourly = log[["stw_kn", "shaft_power_kw"]].resample("1h").mean()
samples = log["shaft_power_kw"].resample("1h").count()
print(hourly.head(3).round(1))
print(samples.value_counts().sort_index().tail(4))
print((samples < 12).sum(), len(samples))
