"""Sea days of one ship with the Admiralty and fuel coefficients, as in Listings 8.4 and 8.6."""
import duckdb
import numpy as np
import pandas as pd

MAINTENANCE = ["UW_HULL_CLEAN", "DRYDOCK_RECOAT"]


def ship_days(vessel):
    con = duckdb.connect("data/fleet.duckdb", read_only=True)
    days = con.execute("""
        SELECT r.report_id, r.report_utc, r.condition, r.wave_m_rep, r.shaft_power_kw, r.speed_tw_kn,
               r.distance_tw_nm / r.steaming_hours AS stw_kn,
               (r.draft_fwd_m + r.draft_aft_m) / 2 AS draught_m,
               r.me_foc_mt / r.steaming_hours * 24 AS fuel_t_day,
               EXISTS (SELECT 1 FROM flags AS f
                       WHERE f.report_id = r.report_id AND f.action = 'exclude') AS excluded
        FROM reports AS r
        WHERE r.vessel = ? AND r.report_type = 'NOON' AND r.steaming_hours >= 23
        ORDER BY r.report_utc""", [vessel]).df()
    con.close()
    hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv").query("vessel == @vessel")
    displacement = np.interp(days["draught_m"], hydro["mean_draft_m"], hydro["displacement_t"])
    days["admiralty"] = displacement ** (2 / 3) * days["stw_kn"] ** 3 / days["shaft_power_kw"]
    days["fuel_coefficient"] = displacement ** (2 / 3) * days["speed_tw_kn"] ** 3 / days["fuel_t_day"]
    events = maintenance(vessel)
    days["period"] = np.searchsorted(events["event_date"].to_numpy(), days["report_utc"].to_numpy())
    return days


def maintenance(vessel):
    events = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
    events = events[(events["vessel"] == vessel) & events["event_type"].isin(MAINTENANCE)]
    return events.sort_values("event_date").reset_index(drop=True)
