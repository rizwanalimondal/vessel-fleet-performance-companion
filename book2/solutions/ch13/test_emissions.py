"""Exercise 13.6: written before reading the draft. Two engines on different fuels."""
from math import isclose

import pandas as pd
import pytest

import draft_emissions
import emissions


@pytest.fixture(params=[emissions, draft_emissions], ids=["emissions", "draft"])
def module(request):
    return request.param


def test_each_engine_uses_its_own_fuel(module, request):
    if module is draft_emissions:
        request.applymarker(pytest.mark.xfail(strict=True, reason="one factor for both engines"))
    reports = pd.DataFrame({"me_foc_mt": [20.0], "me_fuel": ["VLSFO"],
                            "ae_foc_mt": [2.0], "ae_fuel": ["MGO"]})
    # 20 t of VLSFO at 3.114 and 2 t of MGO at 3.206, from reference/fuel_properties.csv
    assert isclose(module.daily_co2(reports).iloc[0], 20 * 3.114 + 2 * 3.206)


def test_an_unknown_fuel_is_not_silently_zero(module):
    reports = pd.DataFrame({"me_foc_mt": [20.0], "me_fuel": ["LNG"],
                            "ae_foc_mt": [2.0], "ae_fuel": ["MGO"]})
    assert pd.isna(module.daily_co2(reports).iloc[0])
