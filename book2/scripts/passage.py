"""Passage calculations that later chapters rely on (Chapter 13)."""
import numpy as np


def mean_speed(reports):
    """Mean speed over a passage: total distance over total steaming hours (Section 4.4)."""
    return reports["distance_og_nm"].sum() / reports["steaming_hours"].sum()


def interval_hours(reports):
    """Elapsed hours between consecutive reports, from their UTC times (Section 4.3)."""
    return reports["report_utc"].diff().dt.total_seconds() / 3600


def speed_exponent(ln_speed, ln_fuel):
    """Speed exponent n of fuel = k V^n, from speed regressed on fuel (Section 10.6)."""
    return 1 / np.polyfit(ln_fuel, ln_speed, 1)[0]
