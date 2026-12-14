import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
bunkers = pd.read_csv("data/raw/bunker_log.csv", parse_dates=["stem_date"])

fulmar = reports[reports["vessel"] == "Fulmar"].drop_duplicates(subset=["vessel", "report_utc"])
fulmar = fulmar.assign(report_date=fulmar["report_utc"].dt.normalize())

stems = bunkers.loc[bunkers["vessel"] == "Fulmar", ["stem_date", "port", "bdn_qty_mt"]]
joined = fulmar.merge(stems, left_on="report_date", right_on="stem_date",
                      how="left", validate="many_to_one")

print(len(fulmar), len(joined))
print(joined["bdn_qty_mt"].notna().sum(), len(stems))
print(joined.loc[joined["bdn_qty_mt"].notna(), ["report_utc", "report_type", "port", "bdn_qty_mt"]].tail(4))
