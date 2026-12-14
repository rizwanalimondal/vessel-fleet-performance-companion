"""Exercise 13.5: tests at the zone boundaries and of fuel_gap on a day of bunkering."""
import pandas as pd
import pytest

from quality import fuel_gap
from units import zone_offset


@pytest.mark.parametrize("lon, zone", [(7.49, 0), (7.51, 1), (-7.49, 0), (-7.51, -1),
                                       (172.49, 11), (172.51, 12), (-172.51, -12)])
def test_zone_either_side_of_the_boundary(lon, zone):
    assert zone_offset(lon) == zone


def test_zone_on_the_boundary_follows_the_rounding_convention():
    # floor(lon / 15 + 0.5) puts each boundary meridian in the zone to its east
    assert (zone_offset(7.5), zone_offset(-7.5)) == (1, 0)


def test_fuel_gap_ignores_a_gap_on_a_day_of_bunkering():
    t = pd.DataFrame({"vessel": ["A"] * 4,
                      "gap_mt": [0.4, 12.0, 0.3, 12.0],
                      "bunkered_mt": [0.0, 1500.0, 0.0, 0.0]})
    # the gap on the day of delivery belongs to bunker_gap; the same gap without a delivery is flagged
    assert fuel_gap(t).tolist() == [False, False, False, True]
