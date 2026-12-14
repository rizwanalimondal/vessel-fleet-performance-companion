import pandas as pd

from quality import draught_spike, fuel_gap, rob_step


def sample():
    return pd.DataFrame({
        "vessel": ["Test"] * 6, "report_type": ["NOON"] * 6, "bunkered_mt": [0.0] * 6,
        "gap_mt": [-0.2, 99.8, -100.1, -0.3, 18.1, -0.1],
        "draft_fwd_m": [12.10, 12.12, 12.11, 12.09, 12.10, 12.11],
        "draft_aft_m": [12.68, 12.70, 12.69, 12.96, 12.70, 12.71]})


def test_rob_step_marks_the_wrong_report():
    assert rob_step(sample()).tolist() == [False, True, False, False, False, False]


def test_fuel_gap_ignores_a_rob_step():
    assert fuel_gap(sample()).tolist() == [False, False, False, False, True, False]


def test_draught_spike():
    assert draught_spike(sample()).tolist() == [False, False, False, True, False, False]


def test_power_zero_whether_the_meter_is_text_or_boolean():
    from quality import power_zero
    for meter in ["yes", True]:
        t = pd.DataFrame({"report_type": ["NOON", "NOON"], "shaft_power_meter": [meter, meter],
                          "shaft_power_kw": [0.0, 4100.0]})
        assert power_zero(t).tolist() == [True, False]
