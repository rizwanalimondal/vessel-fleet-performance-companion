import pandas as pd

log = pd.read_parquet("data/raw/fleet/logger/shearwater_logger_5min.parquet")
reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reports = reports.sort_values(["report_id", "revision"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
ship = reports[reports["vessel"] == "Shearwater"].sort_values("report_utc")
log["timestamp"] = log["timestamp"].dt.as_unit("us")

log = pd.merge_asof(log.sort_values("timestamp"), ship[["report_utc", "report_id"]],
                    left_on="timestamp", right_on="report_utc", direction="forward")
log["stw_cubed"] = log["stw_kn"] ** 3

windows = log.groupby("report_id").agg(samples=("shaft_power_kw", "count"),
                                       power_kw=("shaft_power_kw", "mean"),
                                       stw_kn=("stw_kn", "mean"),
                                       stw_cubed=("stw_cubed", "mean"))
windows["cube_ratio"] = windows["stw_cubed"] / windows["stw_kn"] ** 3

days = ship.merge(windows, on="report_id")
days = days[(days["report_type"] == "NOON") & (days["steaming_hours"] >= 23)
            & (days["samples"] >= 250) & (days["shaft_power_kw"] > 0)]
ratio = days["power_kw"] / days["shaft_power_kw"]
print(len(days), round(ratio.median(), 4))
print(days["cube_ratio"].describe().round(4))
print(days.nlargest(3, "cube_ratio")[["report_utc", "speed_tw_kn", "stw_kn", "cube_ratio"]].round({"stw_kn": 2, "cube_ratio": 3}))
