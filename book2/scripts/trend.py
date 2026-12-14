"""Trend in speed loss since a ship's last hull event, and the sentence that reports it (Chapter 16)."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

HULL_EVENTS = ["DRYDOCK_RECOAT", "UW_HULL_CLEAN", "PROPELLER_POLISH"]
NAMES = {"DRYDOCK_RECOAT": "dry dock", "UW_HULL_CLEAN": "hull cleaning", "PROPELLER_POLISH": "propeller polish"}
MIN_DAYS = 30


def all_events():
    """The ship's maintenance log, with events confirmed afterwards from other sources added."""
    logged = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
    added = pd.read_csv("reference/maintenance_additions.csv", parse_dates=["event_date"])
    return pd.concat([logged, added.drop(columns="source")], ignore_index=True)


def last_hull_event(vessel, before):
    events = all_events()
    events = events[(events["vessel"] == vessel) & events["event_type"].isin(HULL_EVENTS)
                    & (events["event_date"] < before)]
    return events.sort_values("event_date").iloc[-1]


def trend_since(days, event_date):
    """Slope of speed loss in points a month since the event, with HAC standard error, as in Section 10.7."""
    after = days[days["report_utc"] > event_date]
    if len(after) < MIN_DAYS:
        return {"days": len(after), "slope": np.nan, "low": np.nan, "high": np.nan, "months": np.nan}
    months = (after["report_utc"] - event_date).dt.days / 30.44
    fit = sm.OLS(after["speed_loss_pct"].to_numpy(), sm.add_constant(months.to_numpy())).fit(
        cov_type="HAC", cov_kwds={"maxlags": 7})
    slope, se = fit.params[1], fit.bse[1]
    return {"days": len(after), "slope": slope, "low": slope - 1.96 * se, "high": slope + 1.96 * se,
            "months": months.max()}


def sentence(name, event, t):
    """One sentence of status, in the form of Book 1, Section 6.8.1."""
    since = f"since the {NAMES[event['event_type']]} at {event['port']} in {event['event_date']:%B %Y}"
    if np.isnan(t["slope"]):
        return f"{name}: too few calm days {since} to estimate a trend ({t['days']} days)."
    numbers = (f"{abs(t['slope']):.2f} points a month, interval {abs(t['high']):.2f} to {abs(t['low']):.2f}; "
               f"{t['days']} calm days") if t["high"] < 0 else (
               f"{t['slope']:+.2f} points a month, interval {t['low']:+.2f} to {t['high']:+.2f}; {t['days']} calm days")
    if t["high"] < 0:
        return f"{name}: speed loss increasing {since} ({numbers})."
    if t["low"] > 0:
        return (f"{name}: speed loss apparently decreasing {since} ({numbers}); "
                "no hull process explains this, so the data are to be checked before the figure is used.")
    return f"{name}: no trend in speed loss detectable {since} ({numbers})."
