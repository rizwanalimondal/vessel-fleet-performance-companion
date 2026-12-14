"""Exercise 5.6: MV Razorbill's fixed-width abstract against the truth file (the reader is Listing 17.1)."""
import numpy as np
import pandas as pd

from abstract import read_abstract

parsed = read_abstract("data/raw/fleet/raw/razorbill_legacy_abstract.txt", "Razorbill")
clean = pd.read_csv("data/truth/fleet/noon_reports_fleet_clean.csv", parse_dates=["report_utc"])
clean = clean[clean["vessel"] == "Razorbill"]
both = parsed.merge(clean, on="report_utc", suffixes=("", "_true"), validate="one_to_one")
print(len(parsed), "reports read;", len(clean), "in the truth file;", len(both), "matched")

injected = pd.read_csv("data/truth/fleet/injected_errors.csv")
injected = set(injected.loc[injected["vessel"] == "Razorbill", "report_id"])
printed = {"lat": 0.001, "lon": 0.001, "distance_og_nm": 0.5, "distance_tw_nm": 0.5, "blr_foc_mt": 0.05, "steaming_hours": 0.05}
for column in ["lat", "lon", "course_deg", "draft_fwd_m", "draft_aft_m", "steaming_hours", "distance_og_nm",
               "distance_tw_nm", "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt",
               "ae_foc_mt", "blr_foc_mt", "lcv_mj_kg", "wave_m_rep", "rob_mt"]:
    wrong = ~np.isclose(both[column], both[f"{column}_true"], atol=printed.get(column, 0.005), equal_nan=True)
    unexplained = set(both.loc[wrong, "report_id"]) - injected
    if wrong.any():
        print(f"{column}: {wrong.sum()} differences, {len(unexplained)} not explained by an injected error")
