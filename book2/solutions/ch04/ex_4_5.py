"""Exercise 4.5: logger records and mean speed over the ground for each noon report period."""
import pandas as pd

from common import latest_reports

log = pd.read_parquet("data/raw/fleet/logger/shearwater_logger_5min.parquet")
log["timestamp"] = log["timestamp"].dt.as_unit("us")
ship = latest_reports().query("vessel == 'Shearwater'")
log = pd.merge_asof(log.sort_values("timestamp"), ship[["report_utc", "report_id"]],
                    left_on="timestamp", right_on="report_utc", direction="forward")
windows = log.groupby("report_id").agg(records=("sog_kn", "count"), logger_sog_kn=("sog_kn", "mean"))
days = ship.merge(windows, on="report_id")
days = days[(days["report_type"] == "NOON") & (days["steaming_hours"] >= 23)].copy()
days["difference_kn"] = days["speed_og_kn"] - days["logger_sog_kn"]
print(days["records"].describe().round(1).to_string())
print(f"median difference {days['difference_kn'].median():+.3f} kn")
largest = days.reindex(days["difference_kn"].abs().sort_values(ascending=False).index).head(5)
print(largest[["report_utc", "steaming_hours", "records", "speed_og_kn", "logger_sog_kn", "difference_kn"]]
      .to_string(index=False, float_format="%.2f"))
