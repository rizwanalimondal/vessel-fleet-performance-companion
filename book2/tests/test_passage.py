"""Checks of the passage calculations, which any version of them must pass."""
from math import isclose

import numpy as np
import pandas as pd
import pytest

import assistant_draft
import passage


FIRST_DRAFT = pytest.mark.xfail(strict=True, reason="assistant's first draft")


@pytest.fixture(params=[passage, pytest.param(assistant_draft, marks=FIRST_DRAFT)],
                ids=["passage", "assistant_draft"])
def module(request):
    return request.param


def test_mean_speed_weights_by_hours(module):
    reports = pd.DataFrame({"steaming_hours": [24.0, 24.0, 4.0],
                            "distance_og_nm": [300.0, 300.0, 20.0],
                            "speed_og_kn": [12.5, 12.5, 5.0]})
    assert isclose(module.mean_speed(reports), 620 / 52)


def test_interval_on_a_day_the_clocks_go_forward(module):
    reports = pd.DataFrame({
        "report_smt": pd.to_datetime(["2023-01-25 12:00", "2023-01-26 12:00"]),
        "report_utc": pd.to_datetime(["2023-01-25 15:00", "2023-01-26 14:00"])})
    assert module.interval_hours(reports).iloc[1] == 23.0


def test_speed_exponent_survives_speed_error(module):
    rng = np.random.default_rng(5)
    ln_v_true = np.log(rng.uniform(11.0, 14.0, size=600))
    ln_fuel = 3.2 * ln_v_true + rng.normal(0, 0.03, size=600)
    ln_v = ln_v_true + rng.normal(0, 0.03, size=600)
    assert abs(module.speed_exponent(ln_v, ln_fuel) - 3.2) < 0.15
