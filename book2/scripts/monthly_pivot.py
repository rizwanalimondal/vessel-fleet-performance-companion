import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
fulmar = reports[(reports["vessel"] == "Fulmar") & (reports["report_utc"].dt.year == 2024)]
fulmar = fulmar.drop_duplicates(subset=["vessel", "report_utc"])
fulmar = fulmar.assign(month=fulmar["report_utc"].dt.month)

by_month = fulmar.groupby("month")[["me_foc_mt", "ae_foc_mt", "blr_foc_mt"]].sum()
print(by_month.head(3).round(1))

table = fulmar.pivot_table(index="month", columns="report_type", values="ae_foc_mt",
                           aggfunc="mean")
print(table.head(3).round(2))
