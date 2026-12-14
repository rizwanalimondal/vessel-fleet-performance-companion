import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                      parse_dates=["report_utc", "received_utc"])
copies = reports.groupby("report_id")["revision"].transform("size")
print(reports.loc[copies > 1, "report_id"].nunique(), "report identifiers occur more than once")

example = reports[reports["report_id"] == "SHE00040"]
print(example[["report_id", "revision", "received_utc", "me_foc_mt", "rob_mt"]])

latest = reports.sort_values(["report_id", "revision", "received_utc"])
latest = latest.drop_duplicates(subset="report_id", keep="last")
latest = latest.drop_duplicates(subset=["vessel", "report_utc"], keep="last")
print(len(reports), len(latest))

clean = pd.read_csv("data/truth/fleet/noon_reports_fleet_clean.csv")
clean = clean[clean["vessel"] != "Razorbill"]
print(len(clean), set(clean["report_id"]) == set(latest["report_id"]))
