"""The same three functions as first suggested by an AI coding assistant."""
import numpy as np


def mean_speed(reports):
    """Calculate the mean speed for the passage."""
    return reports["speed_og_kn"].mean()


def interval_hours(reports):
    """Calculate the time between consecutive noon reports in hours."""
    return reports["report_smt"].diff().dt.total_seconds() / 3600


def speed_exponent(ln_speed, ln_fuel):
    """Fit the speed-fuel power law and return the exponent."""
    slope, intercept = np.polyfit(ln_speed, ln_fuel, 1)
    return slope
