import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reports = reports.sort_values(["report_id", "revision"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
at_sea = reports[reports["report_type"].isin(["NOON", "ARRIVAL"])]

implied = at_sea["distance_og_nm"] / at_sea["steaming_hours"]
odd = (implied - at_sea["speed_og_kn"]).abs() > 0.5
print(odd.sum(), len(at_sea))
good = at_sea[~odd]

speeds = good.groupby("vessel").agg(simple=("speed_og_kn", "mean"),
                                     distance=("distance_og_nm", "sum"),
                                     hours=("steaming_hours", "sum"))
speeds["weighted"] = speeds["distance"] / speeds["hours"]
speeds["difference_pct"] = (speeds["simple"] / speeds["weighted"] - 1) * 100
print(speeds[["simple", "weighted", "difference_pct"]].round(2))
