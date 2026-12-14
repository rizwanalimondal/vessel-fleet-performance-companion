import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
print(reports.shape)

is_fulmar = reports["vessel"] == "Fulmar"
in_2024 = reports["report_utc"].dt.year == 2024
fulmar = reports[is_fulmar & in_2024]
print(len(fulmar))

columns = ["report_utc", "report_type", "rob_mt", "me_foc_mt", "ae_foc_mt"]
print(fulmar[columns].head(3))
print(fulmar["report_type"].value_counts())
