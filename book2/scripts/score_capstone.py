"""MV Razorbill's onboarding scored against the truth files."""
import duckdb
import numpy as np
import pandas as pd

from abstract import add_ports, read_abstract
from hull_monthly import calm_sea_days
from onboard import ABSTRACT, FIRST_ORIGIN, OPEN_VOYAGES
from uncertainty import se_mean

rows = []

# 1. The parser: every report found, and every field equal to the truth within the precision printed
parsed = add_ports(read_abstract(ABSTRACT, "Razorbill"), pd.read_csv("data/raw/fleet/ports.csv"),
                   FIRST_ORIGIN, OPEN_VOYAGES)
clean = pd.read_csv("data/truth/fleet/noon_reports_fleet_clean.csv", parse_dates=["report_utc"])
clean = clean[clean["vessel"] == "Razorbill"]
both = parsed.merge(clean, on="report_utc", suffixes=("", "_true"))
tolerance = {"lat": 0.001, "lon": 0.001, "distance_og_nm": 0.5, "distance_tw_nm": 0.5, "blr_foc_mt": 0.05,
             "steaming_hours": 0.05}
differ = set()
for column in ["voyage_id", "from_port", "to_port", "eu_scope_pct", "report_type", "condition", "me_fuel"]:
    differ |= set(both.loc[both[column].astype(str) != both[f"{column}_true"].astype(str), "report_id"])
for column in ["lat", "lon", "draft_fwd_m", "draft_aft_m", "steaming_hours", "distance_og_nm", "distance_tw_nm",
               "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt", "ae_foc_mt", "blr_foc_mt",
               "lcv_mj_kg", "wind_bf_rep", "wave_m_rep", "rob_mt"]:
    wrong = ~np.isclose(both[column], both[f"{column}_true"], atol=tolerance.get(column, 0.005), equal_nan=True)
    differ |= set(both.loc[wrong, "report_id"])
injected = pd.read_csv("data/truth/fleet/injected_errors.csv")
injected = set(injected.loc[injected["vessel"] == "Razorbill", "report_id"])
rows.append(("reports parsed", len(parsed), len(clean)))
rows.append(("reports differing from the truth, other than injected errors", len(differ - injected), 0))

# 2. The flags
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    flagged = set(con.sql("SELECT report_id FROM flags WHERE report_id LIKE 'RAZ%'").df()["report_id"])
rows.append(("injected errors flagged (duplicates excluded)", len(flagged & injected), len(injected) - 2))
rows.append(("flagged reports without an injected error", len(flagged - injected), 0))

# 3. The speed log
truth = pd.read_csv("data/truth/fleet/truth_reports.csv",
                    usecols=["report_id", "log_bias", "speed_loss_true_pct", "F"])
days = calm_sea_days("Razorbill").merge(truth, on="report_id")
bias = days["speed_tw_kn"] - days["stw_kn"]
rows.append(("speed log bias, kn (standard error)", f"{bias.mean():.2f} ({se_mean(bias):.3f})",
             f"{days['log_bias'].mean():.2f}"))

# 4. The in-scope fuel of 2025
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    tabled = con.execute("SELECT sum(mass_t * scope) FROM fuel_use WHERE vessel = 'Razorbill' AND year = 2025"
                         ).fetchall()[0][0]
true_scope = clean[clean["report_utc"].dt.year == 2025]
true_fuel = ((true_scope["me_foc_mt"] + true_scope["ae_foc_mt"] + true_scope["blr_foc_mt"])
             * true_scope["eu_scope_pct"] / 100).sum()
rows.append(("in-scope fuel 2025, t", f"{tabled:.1f}", f"{true_fuel:.1f}"))

print(pd.DataFrame(rows, columns=["check", "result", "truth"]).to_string(index=False))
