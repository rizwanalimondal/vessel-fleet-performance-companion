"""Exercise 14.6: the carbon factors fixed by a test, in the constants file with the three new rows."""
import pytest

from constants import constant, load_constants, overlaps

PATH = "solutions/ch14/files/regulatory_constants.csv"


@pytest.fixture(scope="module")
def table():
    return load_constants(PATH)


@pytest.mark.parametrize("name, value", [("cf_hfo", 3.114), ("cf_lfo", 3.151), ("cf_mdo_mgo", 3.206)])
def test_carbon_factors_from_the_guidelines(table, name, value):
    assert constant(table, name, "2025-06-30") == value


def test_new_rows_keep_the_file_consistent(table):
    assert overlaps(table).empty and table["source"].notna().all()


def test_a_factor_before_the_period_is_refused(table):
    with pytest.raises(LookupError):
        constant(table, "cf_hfo", "2022-12-31")
