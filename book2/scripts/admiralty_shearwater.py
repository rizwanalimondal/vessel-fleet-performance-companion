import json
import numpy as np
import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reports = reports.sort_values(["report_id", "revision"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
ship = reports[reports["vessel"] == "Shearwater"].sort_values("report_utc")

with open("data/raw/fleet/hindcast/shearwater_hindcast.json") as file:
    weather = pd.DataFrame(json.load(file)["records"])
weather["time_utc"] = pd.to_datetime(weather["time_utc"]).dt.tz_localize(None).dt.as_unit("us")
weather = pd.merge_asof(weather.sort_values("time_utc"), ship[["report_utc", "report_id"]],
                        left_on="time_utc", right_on="report_utc", direction="forward")
waves = weather.groupby("report_id")["hs_m"].mean().rename("hc_wave_m")
ship = ship.merge(waves, on="report_id", how="left", validate="one_to_one")
hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv")
hydro = hydro[hydro["vessel"] == "Shearwater"]

days = ship[(ship["report_type"] == "NOON") & (ship["condition"] == "LADEN")
            & (ship["hc_wave_m"] <= 2.0) & (ship["shaft_power_kw"] > 0)].copy()
draught = (days["draft_fwd_m"] + days["draft_aft_m"]) / 2
days["disp_t"] = np.interp(draught, hydro["mean_draft_m"], hydro["displacement_t"])

for name, hours in [("c_24", 24), ("c_hours", days["steaming_hours"])]:
    speed = days["distance_tw_nm"] / hours
    days[name] = days["disp_t"] ** (2 / 3) * speed ** 3 / days["shaft_power_kw"]

days = days[days["steaming_hours"].isin([23, 24, 25])]
print(days.groupby("steaming_hours")[["c_24", "c_hours"]].agg(["count", "median"]).round(1))
spread = days[["c_24", "c_hours"]].std() / days[["c_24", "c_hours"]].mean() * 100
print(spread.round(1))
truth = pd.read_csv("data/truth/fleet/truth_reports.csv")
days = days.merge(truth[["report_id", "F"]], on="report_id", validate="one_to_one")
days["inverse_f"] = 1 / days["F"]
print(days[["c_24", "c_hours", "inverse_f"]].corr().loc["inverse_f"].round(2))

quarter = days["report_utc"].dt.to_period("Q")
quarterly = days.groupby(quarter)[["c_24", "c_hours", "inverse_f"]].median()
print(len(quarterly), quarterly.corr().loc["inverse_f"].round(2).tolist())
