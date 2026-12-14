import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
fulmar = reports[(reports["vessel"] == "Fulmar") & (reports["report_utc"].dt.year == 2024)]

print(fulmar[["me_foc_mt", "ae_foc_mt", "blr_foc_mt", "rob_mt"]].isna().sum())

consumed = fulmar["me_foc_mt"] + fulmar["ae_foc_mt"] + fulmar["blr_foc_mt"]
print(consumed.isna().sum(), round(consumed.sum(), 2))

as_excel = fulmar[["me_foc_mt", "ae_foc_mt", "blr_foc_mt"]].fillna(0).sum(axis=1)
print(round(as_excel.sum(), 2))
