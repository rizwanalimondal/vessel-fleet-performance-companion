"""MV Shearwater's laden days in moderate weather, with the Admiralty coefficient in log form."""
import duckdb
import numpy as np
import pandas as pd


def calm_days(vessel="Shearwater"):
    con = duckdb.connect("data/fleet.duckdb", read_only=True)
    days = con.sql("""
        SELECT r.report_id, r.report_utc, r.shaft_power_kw,
               r.distance_tw_nm / r.steaming_hours AS stw_kn,
               (r.draft_fwd_m + r.draft_aft_m) / 2 AS draught_m
        FROM reports AS r
        WHERE r.vessel = ? AND r.report_type = 'NOON' AND r.steaming_hours >= 23
          AND r.condition = 'LADEN' AND r.wave_m_rep <= 2
          AND NOT EXISTS (SELECT 1 FROM flags AS f
                          WHERE f.report_id = r.report_id AND f.action = 'exclude')
        ORDER BY r.report_utc
    """, params=[vessel]).df()
    con.close()
    hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv")
    hydro = hydro[hydro["vessel"] == vessel]
    displacement = np.interp(days["draught_m"], hydro["mean_draft_m"], hydro["displacement_t"])
    admiralty = displacement ** (2 / 3) * days["stw_kn"] ** 3 / days["shaft_power_kw"]
    days["level"] = 100 * np.log(admiralty)
    return days
