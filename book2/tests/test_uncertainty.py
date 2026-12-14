from math import isclose

from uncertainty import bootstrap_difference, effective_n, lag1, minimum_detectable_change


def test_effective_sample_size():
    assert isclose(effective_n(100, 0.5), 100 / 3) and effective_n(100, -0.2) == 100


def test_lag1_of_a_straight_line():
    assert isclose(lag1([1, 2, 3, 4, 5, 6]), 1.0)


def test_bootstrap_of_constant_series():
    assert bootstrap_difference([2.0] * 20, [5.0] * 20) == (3.0, 3.0)


def test_minimum_detectable_change():
    assert isclose(minimum_detectable_change(1.0), 2.8)
