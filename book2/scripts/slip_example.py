import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
puffin = reports[(reports["vessel"] == "Puffin") & (reports["report_utc"].between("2024-01-01", "2024-01-06"))]
columns = ["report_id", "steaming_hours", "speed_og_kn", "me_foc_mt", "ae_foc_mt", "rob_mt"]
print(puffin[columns])
