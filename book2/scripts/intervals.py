import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                      parse_dates=["report_utc", "report_smt", "received_utc"])
reports = reports.sort_values(["report_id", "revision"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
reports = reports.sort_values(["vessel", "report_utc"])

reports["interval_h"] = reports.groupby("vessel")["report_utc"].diff().dt.total_seconds() / 3600
reports["previous_type"] = reports.groupby("vessel")["report_type"].shift(1)

sea_day = (reports["report_type"] == "NOON") & (reports["previous_type"] == "NOON")
days = reports[sea_day]
print(days["interval_h"].value_counts().sort_index())

difference = (days["steaming_hours"] - days["interval_h"]).abs()
print(len(days), difference.max())
