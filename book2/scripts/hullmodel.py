"""The noon-report hull model of Book 1, Section 5.5, for the version 2 fleet (Chapter 10)."""
import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from weather import period_weather

HULL_EVENTS = ["DRYDOCK_RECOAT", "UW_HULL_CLEAN", "PROPELLER_POLISH"]
TERMS = "ln_foc + ln_disp + hs_head + wind_head_kn + months"


def model_days(vessel, max_wave_m=2.5):
    """Full sea days without exclude flags, with the model's variables and an indicator per event."""
    con = duckdb.connect("data/fleet.duckdb", read_only=True)
    reports = con.sql("""
        SELECT r.* FROM reports AS r
        WHERE r.vessel = ?
          AND NOT EXISTS (SELECT 1 FROM flags AS f
                          WHERE f.report_id = r.report_id AND f.action = 'exclude')
        ORDER BY r.report_utc
    """, params=[vessel]).df()
    con.close()
    days = reports.merge(period_weather(vessel, reports), on="report_id")
    days = days[(days["report_type"] == "NOON") & (days["steaming_hours"] >= 23)
                & (days["hs_m"] <= max_wave_m)].copy()

    hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv")
    hydro = hydro[hydro["vessel"] == vessel]
    draught = (days["draft_fwd_m"] + days["draft_aft_m"]) / 2
    days["ln_disp"] = np.log(np.interp(draught, hydro["mean_draft_m"], hydro["displacement_t"]))
    days["ln_foc"] = np.log(days["me_foc_mt"] / days["steaming_hours"] * days["lcv_mj_kg"] / 42.7)
    days["ln_v"] = np.log(days["speed_og_kn"] - days["current_kn"])
    days["months"] = (days["report_utc"] - pd.Timestamp("2023-01-01")).dt.days / 30.44

    events = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
    events = events[(events["vessel"] == vessel) & events["event_type"].isin(HULL_EVENTS)]
    names = []
    for _, event in events.iterrows():
        name = f"{event['event_type'].lower()}_{event['event_date']:%Y%m}"
        days[name] = (days["report_utc"] >= event["event_date"]).astype(int)
        names.append(name)
    return days.dropna(subset=["ln_v", "ln_foc", "ln_disp"]), names


def fit(days, events, hac_lags=7):
    """Speed on fuel, displacement, weather, time and events, with autocorrelation-robust errors."""
    formula = "ln_v ~ " + TERMS + "".join(f" + {name}" for name in events)
    return smf.ols(formula, data=days).fit(cov_type="HAC", cov_kwds={"maxlags": hac_lags})


def hull_terms(model, events):
    """Exponent, monthly speed change and event steps in per cent, with 95 per cent intervals."""
    interval = model.conf_int()
    rows = [{"term": "speed exponent", "estimate": 1 / model.params["ln_foc"],
             "low": 1 / interval.loc["ln_foc", 1], "high": 1 / interval.loc["ln_foc", 0]}]
    for term in ["months"] + events:
        rows.append({"term": term, "estimate": 100 * model.params[term],
                     "low": 100 * interval.loc[term, 0], "high": 100 * interval.loc[term, 1]})
    return pd.DataFrame(rows).set_index("term")


def true_terms(days, events):
    """The same time and event terms fitted to the true speed change in the truth file."""
    truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "speed_loss_true_pct"]]
    days = days.merge(truth, on="report_id", validate="one_to_one")
    formula = "speed_loss_true_pct ~ months" + "".join(f" + {name}" for name in events)
    return smf.ols(formula, data=days).fit().params.drop("Intercept")
