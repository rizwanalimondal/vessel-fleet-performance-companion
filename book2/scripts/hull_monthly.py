"""Speed loss on calm sea days for every ship, and its monthly mean with an interval (Chapter 16)."""
import duckdb
import numpy as np
import pandas as pd

from reference import load_curves, power_at_displacement, reference_speed, version_for
from uncertainty import lag1, se_mean
from weather import period_weather


def shaft_power(days, vessel):
    """Measured shaft power, or, on a ship without a torque meter, power from fuel and the shop-test SFOC."""
    if days["shaft_power_kw"].notna().all():
        return days["shaft_power_kw"], "torque meter"
    shop = pd.read_csv("data/raw/fleet/engine_shop_test_fleet.csv")
    shop = shop[shop["vessel"] == vessel].sort_values("power_kw")
    mcr = shop["power_kw"].max() / shop["load_pct"].max() * 100
    grams = days["me_foc_mt"] * 1e6 / days["steaming_hours"] * days["lcv_mj_kg"] / 42.7
    power = grams / 170.0
    for _ in range(4):
        sfoc = np.interp(power / mcr * 100, shop["load_pct"], shop["sfoc_iso_g_kwh"])
        power = grams / sfoc
    return power, "fuel and shop-test SFOC"


def calm_sea_days(vessel, max_wave_m=2.0):
    with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
        reports = con.execute("""
            SELECT r.* FROM reports AS r
            WHERE r.vessel = ? AND NOT EXISTS (SELECT 1 FROM flags AS f
                                               WHERE f.report_id = r.report_id AND f.action = 'exclude')
            ORDER BY r.report_utc""", [vessel]).df()
    days = reports.merge(period_weather(vessel, reports), on="report_id")
    days = days[(days["report_type"] == "NOON") & (days["steaming_hours"] >= 23) & (days["hs_m"] <= max_wave_m)].copy()
    days["draught_m"] = (days["draft_fwd_m"] + days["draft_aft_m"]) / 2
    days["shaft_power_kw"], source = shaft_power(days, vessel)
    days["stw_kn"] = days["speed_og_kn"] - days["current_kn"]

    curves = load_curves()
    days["version"] = [version_for(curves, vessel, c, t) for c, t in zip(days["condition"], days["report_utc"])]
    days["speed_loss_pct"] = np.nan
    for (condition, version), group in days.groupby(["condition", "version"]):
        curve = curves[(curves["vessel"] == vessel) & (curves["condition"] == condition) & (curves["version"] == version)]
        power = power_at_displacement(group, vessel, curve["displacement_t"].iloc[0])
        expected = reference_speed(curves, vessel, condition, version, power)
        days.loc[group.index, "speed_loss_pct"] = 100 * (group["stw_kn"] / expected - 1)
    days["power_source"] = source
    return days


def monthly(days):
    """Monthly mean speed loss with a 95 per cent interval, using the lag-one correlation of the whole record."""
    r = lag1(days["speed_loss_pct"])
    month = days["report_utc"].dt.to_period("M")
    rows = []
    for period, group in days.groupby(month):
        values = group["speed_loss_pct"]
        se = se_mean(values, r) if len(values) > 1 else np.nan
        rows.append({"month": period.to_timestamp(), "days": len(values), "speed_loss_pct": values.mean(),
                     "low": values.mean() - 1.96 * se, "high": values.mean() + 1.96 * se})
    return pd.DataFrame(rows)
