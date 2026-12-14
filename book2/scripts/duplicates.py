import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
fulmar = reports[(reports["vessel"] == "Fulmar") & (reports["report_utc"].dt.year == 2024)]

repeated = fulmar.duplicated(subset=["vessel", "report_utc"], keep=False)
print(fulmar.loc[repeated, ["row_id", "report_utc", "me_foc_mt", "rob_mt"]])

unique = fulmar.drop_duplicates(subset=["vessel", "report_utc"])
print(len(fulmar), len(unique))
