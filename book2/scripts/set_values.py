import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])

reports["me_foc_mt"][reports["me_foc_mt"].isna()] = 0
print(reports["me_foc_mt"].isna().sum())

missing = reports["me_foc_mt"].isna()
reports.loc[missing, "check"] = "ME consumption missing"
print(reports["check"].value_counts())
