from pathlib import Path

import pandas as pd

from quality import flag_table, prepare

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                      parse_dates=["report_utc", "report_smt", "received_utc"])
reports = reports.sort_values(["report_id", "revision", "received_utc"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
reports = reports.drop_duplicates(subset=["vessel", "report_utc"], keep="last")
ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv")
bunkers = pd.read_csv("data/raw/fleet/bunker_log_fleet.csv", parse_dates=["stem_date"])

table = prepare(reports, ships, bunkers)
flags = flag_table(table)
print(len(table), "reports,", flags["report_id"].nunique(), "with at least one flag")
print(flags.groupby(["action", "rule"]).size())

Path("data/clean").mkdir(exist_ok=True)
table.to_csv("data/clean/reports_fleet.csv", index=False)
flags.to_csv("data/clean/flags_fleet.csv", index=False)
