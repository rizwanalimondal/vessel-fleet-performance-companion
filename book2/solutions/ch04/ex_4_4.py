"""Exercise 4.4: Section 4.10's comparison of divisors for MV Gannet and MT Albatross."""
import json

import numpy as np
import pandas as pd

from common import latest_reports

reports = latest_reports()
hydro_all = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv")

for vessel in ["Shearwater", "Gannet", "Albatross"]:
    ship = reports[reports["vessel"] == vessel]
    with open(f"data/raw/fleet/hindcast/{vessel.lower()}_hindcast.json") as file:
        weather = pd.DataFrame(json.load(file)["records"])
    weather["time_utc"] = pd.to_datetime(weather["time_utc"]).dt.tz_localize(None).dt.as_unit("us")
    weather = pd.merge_asof(weather.sort_values("time_utc"), ship[["report_utc", "report_id"]],
                            left_on="time_utc", right_on="report_utc", direction="forward")
    ship = ship.merge(weather.groupby("report_id")["hs_m"].mean().rename("hc_wave_m"), on="report_id", how="left")
    hydro = hydro_all[hydro_all["vessel"] == vessel]
    days = ship[(ship["report_type"] == "NOON") & (ship["condition"] == "LADEN")
                & (ship["hc_wave_m"] <= 2.0) & (ship["shaft_power_kw"] > 0)
                & ship["steaming_hours"].isin([23, 24, 25])].copy()
    draught = (days["draft_fwd_m"] + days["draft_aft_m"]) / 2
    days["disp_t"] = np.interp(draught, hydro["mean_draft_m"], hydro["displacement_t"])
    for name, hours in [("c_24", 24), ("c_hours", days["steaming_hours"])]:
        days[name] = days["disp_t"] ** (2 / 3) * (days["distance_tw_nm"] / hours) ** 3 / days["shaft_power_kw"]
    medians = days.groupby("steaming_hours")[["c_24", "c_hours"]].median()
    counts = days["steaming_hours"].value_counts().sort_index().to_dict()
    spread = (medians.loc[25] - medians.loc[23]).round(1).to_dict()
    print(f"{vessel}: days {counts}; 25-hour median less 23-hour median {spread}")
