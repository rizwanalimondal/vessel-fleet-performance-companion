import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
fulmar = reports[reports["vessel"] == "Fulmar"]
fulmar = fulmar.drop_duplicates(subset=["vessel", "report_utc"])


def tank_change(table):
    ordered = table.sort_values("report_utc")
    return ordered["rob_mt"].shift(1) - ordered["rob_mt"]


as_read = tank_change(fulmar)
shuffled = tank_change(fulmar.sample(frac=1, random_state=7))
print(as_read.equals(shuffled))
print(round(as_read.sum(), 1), round(shuffled.sum(), 1))
