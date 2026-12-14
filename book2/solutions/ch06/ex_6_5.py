"""Exercise 6.5: the logger's faults as a table of flagged periods, applied before the noon-period means."""
import numpy as np
import pandas as pd

log = pd.read_parquet("data/raw/fleet/logger/shearwater_logger_5min.parquet")
log = log.sort_values("timestamp").reset_index(drop=True)
log["timestamp"] = log["timestamp"].dt.as_unit("us")

periods = []
# a frozen speed log: an hour or more of identical speeds through the water while the GPS speed changes
run = (log["stw_kn"] != log["stw_kn"].shift()).cumsum()
frozen = log[(log.groupby(run)["stw_kn"].transform("size") >= 12)
             & (log.groupby(run)["sog_kn"].transform("std") > 0.05)]
for _, block in frozen.groupby(run[frozen.index]):
    periods.append(("frozen speed log", block["timestamp"].min(), block["timestamp"].max(), "stw_kn"))
# torque dropouts: no shaft power while the shaft turns, merged where less than ten minutes apart
dropout = log[log["shaft_power_kw"].isna() & (log["rpm"] > 20)]
start = dropout["timestamp"].diff() > pd.Timedelta("10min")
for _, block in dropout.groupby(start.cumsum()):
    periods.append(("torque dropout", block["timestamp"].min(), block["timestamp"].max(), "shaft_power_kw"))
faults = pd.DataFrame(periods, columns=["fault", "start", "end", "signals"])
print(faults.groupby(["fault", "signals"]).agg(periods=("start", "size"), first=("start", "min"),
                                               last=("end", "max")).to_string())

clean = log.copy()
for _, fault in faults.iterrows():
    inside = clean["timestamp"].between(fault["start"], fault["end"])
    for signal in fault["signals"].split():
        clean.loc[inside, signal] = np.nan

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reports = reports.sort_values(["report_id", "revision"]).drop_duplicates(subset="report_id", keep="last")
ship = reports[reports["vessel"] == "Shearwater"].sort_values("report_utc")
sea = ship[(ship["report_type"] == "NOON") & (ship["steaming_hours"] >= 23)]


def usable_periods(samples):
    joined = pd.merge_asof(samples, ship[["report_utc", "report_id"]], left_on="timestamp",
                           right_on="report_utc", direction="forward")
    counts = joined.groupby("report_id")[["shaft_power_kw", "stw_kn"]].count()
    counts = counts[counts.index.isin(sea["report_id"])]
    return (counts["shaft_power_kw"] >= 250).sum(), ((counts >= 250).all(axis=1)).sum()


for name, samples in [("before", log), ("after", clean)]:
    power_only, both = usable_periods(samples)
    print(f"{name}: {power_only} periods with 250 power samples, {both} with 250 of power and speed through water")
