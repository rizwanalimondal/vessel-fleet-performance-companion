"""Versioned reference curves: which version applies on a date, and the speed it gives (Chapter 14)."""
import numpy as np
import pandas as pd

CURVES = "reference/reference_curves.csv"


def load_curves(path=CURVES):
    return pd.read_csv(path, parse_dates=["effective_from"])


def version_for(curves, vessel, condition, on):
    """The latest version whose effective date is on or before the given date."""
    mine = curves[(curves["vessel"] == vessel) & (curves["condition"] == condition)
                  & (curves["effective_from"] <= on)]
    if mine.empty:
        raise LookupError(f"no {condition} reference curve for {vessel} on {on:%Y-%m-%d}")
    return mine.loc[mine["effective_from"].idxmax(), "version"]


def reference_speed(curves, vessel, condition, version, power_kw):
    """Speed on the curve at the given power, interpolated in logarithms."""
    curve = curves[(curves["vessel"] == vessel) & (curves["condition"] == condition)
                   & (curves["version"] == version)].sort_values("power_kw")
    if curve.empty:
        raise LookupError(f"{vessel} has no {condition} curve {version}")
    return np.exp(np.interp(np.log(power_kw), np.log(curve["power_kw"]), np.log(curve["speed_kn"])))


def power_at_displacement(days, vessel, displacement_t):
    """Shaft power corrected to the curve's displacement by the Admiralty relation, P in proportion to D^(2/3)."""
    hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv")
    hydro = hydro[hydro["vessel"] == vessel]
    actual = np.interp(days["draught_m"], hydro["mean_draft_m"], hydro["displacement_t"])
    return days["shaft_power_kw"] * (displacement_t / actual) ** (2 / 3)
