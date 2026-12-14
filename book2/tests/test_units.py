from math import isclose

import pandas as pd

from units import energy_gj, imo_valid, ms_to_knots, to_utc, wind_from_uv, zone_offset


def test_speed_conversion():
    assert isclose(ms_to_knots(10.0), 19.438, abs_tol=0.001)


def test_northerly_wind():
    speed, direction = wind_from_uv(0.0, -10.0)
    assert isclose(speed, 19.438, abs_tol=0.001) and isclose(direction, 0.0)


def test_zone_boundary():
    assert zone_offset(37.5) == 3 and zone_offset(-38.9) == -3


def test_ship_time_to_utc():
    assert to_utc(pd.Timestamp("2023-01-24 12:00"), -3) == pd.Timestamp("2023-01-24 15:00")


def test_energy_and_imo():
    assert isclose(energy_gj(25.0, 40.5), 1012.5)
    assert imo_valid(9074729) and not imo_valid(9074728)
