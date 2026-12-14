import pandas as pd
import pytest

from reference import load_curves, reference_speed, version_for


@pytest.fixture(scope="module")
def curves():
    return load_curves()


def test_version_in_effect_changes_after_docking(curves):
    assert version_for(curves, "Shearwater", "LADEN", pd.Timestamp("2025-04-02")) == "v1"
    assert version_for(curves, "Shearwater", "LADEN", pd.Timestamp("2025-04-03")) == "v2"


def test_curve_points_are_returned_exactly(curves):
    assert reference_speed(curves, "Shearwater", "LADEN", "v1", 7139.0) == pytest.approx(13.0)


def test_no_curve_before_the_first_version(curves):
    with pytest.raises(LookupError):
        version_for(curves, "Shearwater", "LADEN", pd.Timestamp("2022-12-31"))
