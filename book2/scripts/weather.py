"""Hindcast weather averaged over each report period, in the terms a hull model uses (Chapter 10)."""
import json

import numpy as np
import pandas as pd

KN_PER_MS = 3600 / 1852


def period_weather(vessel, reports):
    """Mean hindcast terms for each report of one ship, matched as in Section 4.6.

    reports needs report_id, report_utc and course_deg, sorted by report_utc.
    """
    with open(f"data/raw/fleet/hindcast/{vessel.lower()}_hindcast.json") as file:
        records = pd.DataFrame(json.load(file)["records"])
    records["time_utc"] = pd.to_datetime(records["time_utc"]).dt.tz_localize(None).dt.as_unit("us")
    records = pd.merge_asof(records.sort_values("time_utc"),
                            reports[["report_utc", "report_id", "course_deg"]],
                            left_on="time_utc", right_on="report_utc", direction="forward")
    heading = np.radians(records["course_deg"])
    east, north = np.sin(heading), np.cos(heading)
    relative = np.radians(records["wave_dir_from_deg"] - records["course_deg"])
    records["hs_head"] = records["hs_m"] ** 2 * (0.1 + 0.9 * (1 + np.cos(relative)) / 2)
    records["wind_head_kn"] = -(records["wind_u_ms"] * east + records["wind_v_ms"] * north) * KN_PER_MS
    records["current_kn"] = (records["current_u_ms"] * east + records["current_v_ms"] * north) * KN_PER_MS
    terms = ["hs_m", "hs_head", "wind_head_kn", "current_kn"]
    return records.groupby("report_id")[terms].mean().reset_index()
