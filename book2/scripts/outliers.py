import duckdb
import numpy as np
import pandas as pd

con = duckdb.connect("data/fleet.duckdb", read_only=True)
days = con.sql("""
    SELECT r.report_id, r.report_utc, r.condition, r.speed_tw_kn, r.wave_m_rep,
           (r.draft_fwd_m + r.draft_aft_m) / 2 AS draught_m,
           r.me_foc_mt / r.steaming_hours * 24 AS fuel_t_day,
           (SELECT string_agg(f.rule, ' ') FROM flags AS f WHERE f.report_id = r.report_id) AS rules
    FROM reports AS r
    WHERE r.vessel = 'Shearwater' AND r.report_type = 'NOON' AND r.steaming_hours >= 23
    ORDER BY r.report_utc
""").df()
hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv").query("vessel == 'Shearwater'")
displacement = np.interp(days["draught_m"], hydro["mean_draft_m"], hydro["displacement_t"])
days["fuel_coefficient"] = displacement ** (2 / 3) * days["speed_tw_kn"] ** 3 / days["fuel_t_day"]


def resistant_z(values):
    """Distance from the median in units of the median absolute deviation, scaled to a standard deviation."""
    median = values.median()
    mad = (values - median).abs().median()
    return (values - median) / (1.4826 * mad)


for column in ["fuel_t_day", "fuel_coefficient"]:
    z = days.groupby("condition")[column].transform(resistant_z)
    extreme = days[z.abs() > 3.5]
    print(column, len(extreme), "extreme,", extreme["rules"].notna().sum(), "of them flagged")

z = days.groupby("condition")["fuel_coefficient"].transform(resistant_z)
unexplained = days[(z.abs() > 3.5) & days["rules"].isna()]
print(unexplained.set_index("report_utc")[["condition", "speed_tw_kn", "wave_m_rep", "fuel_t_day"]].round(2))
print(days["wave_m_rep"].describe()[["50%", "max"]])
