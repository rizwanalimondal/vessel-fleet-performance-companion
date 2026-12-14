"""Three standardised statistics, each sensitive to a different fault (Chapter 11)."""
import duckdb
import numpy as np
import pandas as pd

from alarms import standardise
from hullmodel import fit, model_days
from weather import period_weather

REFERENCE_END = "2024-01-01"     # 2023 is the reference year for every statistic


def _sea_days(vessel):
    con = duckdb.connect("data/fleet.duckdb", read_only=True)
    days = con.sql("""
        SELECT r.* FROM reports AS r
        WHERE r.vessel = ? AND r.report_type = 'NOON' AND r.steaming_hours >= 23
          AND NOT EXISTS (SELECT 1 FROM flags AS f
                          WHERE f.report_id = r.report_id AND f.action = 'exclude')
        ORDER BY r.report_utc
    """, params=[vessel]).df()
    con.close()
    return days


def _result(times, values):
    table = pd.DataFrame({"time": times.to_numpy(), "value": values.to_numpy()}).dropna()
    reference = table.loc[table["time"] < pd.Timestamp(REFERENCE_END), "value"]
    table["z"] = standardise(table["value"], reference)
    return table


def hull_statistic(vessel):
    """Residual of the hull model of Chapter 10: speed at a given fuel rate. Falls with fouling."""
    days, events = model_days(vessel)
    return _result(days["report_utc"], 100 * fit(days, events).resid)


def log_statistic(vessel):
    """Speed log against speed over the ground less current. Falls if the log reads low."""
    days = _sea_days(vessel)
    days = days.merge(period_weather(vessel, days), on="report_id")
    return _result(days["report_utc"], days["speed_tw_kn"] - (days["speed_og_kn"] - days["current_kn"]))


def torque_statistic(vessel):
    """Shaft power per unit of fuel energy. Rises if the torque meter reads high."""
    days = _sea_days(vessel)
    fuel_rate = days["me_foc_mt"] / days["steaming_hours"] * days["lcv_mj_kg"] / 42.7   # as in hullmodel.py
    return _result(days["report_utc"], np.log(days["shaft_power_kw"] / fuel_rate))
