"""Time, unit and identity functions for ship data (Chapter 4)."""
import math

import numpy as np
import pandas as pd

M_PER_NM = 1852               # metres in one nautical mile
KN_PER_MS = 3600 / M_PER_NM   # knots in one metre per second


def ms_to_knots(speed_ms):
    """Speed in knots from metres per second."""
    return speed_ms * KN_PER_MS


def knots_to_ms(speed_kn):
    """Speed in metres per second from knots."""
    return speed_kn / KN_PER_MS


def wind_from_uv(u_ms, v_ms):
    """Wind speed in knots and the direction it blows from, in degrees true.

    u and v are the components towards which the air moves, east and north, in m/s.
    """
    speed_kn = np.hypot(u_ms, v_ms) * KN_PER_MS
    from_deg = np.degrees(np.arctan2(-u_ms, -v_ms)) % 360
    return speed_kn, from_deg


def zone_offset(lon_deg):
    """Offset of nautical zone time from UTC in hours, positive east of Greenwich."""
    return math.floor(lon_deg / 15 + 0.5)


def to_utc(ship_time, offset_h):
    """UTC from ship's time and its offset from UTC in hours."""
    return ship_time - pd.to_timedelta(offset_h, unit="h")


def energy_gj(fuel_t, lcv_mj_kg):
    """Energy in GJ of a fuel mass in tonnes with a lower calorific value in MJ/kg."""
    return fuel_t * lcv_mj_kg


def imo_valid(number):
    """True if a seven-digit IMO ship number has a correct check digit."""
    digits = [int(d) for d in str(number)]
    if len(digits) != 7:
        return False
    total = sum(d * w for d, w in zip(digits[:6], [7, 6, 5, 4, 3, 2]))
    return total % 10 == digits[6]
