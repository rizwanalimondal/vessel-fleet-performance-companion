"""Exercise 4.6: hindcast wave height averaged over the period against the record nearest the report."""
import json

import pandas as pd

from common import latest_reports

ship = latest_reports().query("vessel == 'Shearwater'")
with open("data/raw/fleet/hindcast/shearwater_hindcast.json") as file:
    weather = pd.DataFrame(json.load(file)["records"])
weather["time_utc"] = pd.to_datetime(weather["time_utc"]).dt.tz_localize(None).dt.as_unit("us")
weather = weather.sort_values("time_utc")

period = pd.merge_asof(weather, ship[["report_utc", "report_id"]], left_on="time_utc", right_on="report_utc",
                       direction="forward").groupby("report_id")["hs_m"].mean().rename("hs_period")
nearest = pd.merge_asof(ship[["report_utc", "report_id"]].sort_values("report_utc"),
                        weather[["time_utc", "hs_m"]].rename(columns={"hs_m": "hs_nearest"}),
                        left_on="report_utc", right_on="time_utc", direction="nearest")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv", usecols=["report_id", "hs_true"])
days = (ship[(ship["report_type"] == "NOON") & (ship["steaming_hours"] >= 23)][["report_id"]]
        .merge(period, on="report_id").merge(nearest[["report_id", "hs_nearest"]], on="report_id")
        .merge(truth, on="report_id").dropna())
for column in ["hs_period", "hs_nearest"]:
    error = days[column] - days["hs_true"]
    print(f"{column}: mean absolute error {error.abs().mean():.3f} m, correlation with hs_true "
          f"{days[column].corr(days['hs_true']):.3f}")
