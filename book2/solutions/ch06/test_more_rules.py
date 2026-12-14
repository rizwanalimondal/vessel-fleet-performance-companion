"""Exercise 6.3: checks of three more rules, each on a small table built by hand."""
import pandas as pd

from quality import bunker_gap, fuel_range, speeds_swapped


def test_speeds_swapped_marks_only_the_crossed_report():
    t = pd.DataFrame({"report_type": ["NOON"] * 3, "steaming_hours": [24.0] * 3,
                      "distance_og_nm": [300.0, 300.0, 300.0], "distance_tw_nm": [290.0, 290.0, 300.0],
                      "speed_og_kn": [12.50, 12.08, 12.50], "speed_tw_kn": [12.08, 12.50, 12.50]})
    # report 1 is reported with its speeds exchanged; report 2 has no difference between them to exchange
    assert speeds_swapped(t).tolist() == [False, True, False]


def test_fuel_range_marks_a_slipped_decimal_and_nothing_else():
    t = pd.DataFrame({"vessel": ["A"] * 6, "report_type": ["NOON"] * 5 + ["PORT"],
                      "rate_t_h": [1.00, 1.05, 0.10, 0.98, 1.02, 0.05]})
    assert fuel_range(t).tolist() == [False, False, True, False, False, False]


def test_bunker_gap_needs_both_a_delivery_and_a_gap():
    t = pd.DataFrame({"gap_mt": [12.0, 12.0, 3.0], "bunkered_mt": [1500.0, 0.0, 1500.0]})
    assert bunker_gap(t).tolist() == [True, False, False]
