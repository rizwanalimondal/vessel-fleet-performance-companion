import pytest

from constants import constant, load_constants, overlaps


@pytest.fixture(scope="module")
def table():
    return load_constants()


def test_no_two_values_apply_at_once(table):
    assert overlaps(table).empty


def test_every_value_has_a_source(table):
    assert table["source"].notna().all()


def test_values_from_the_texts(table):
    assert constant(table, "cii_z_pct", "2026-12-31") == 11
    assert constant(table, "cii_z_pct", "2027-01-01") == 13.625
    assert constant(table, "eu_ets_surrender_share", "2024-06-30") == 0.4


def test_a_year_without_a_value_is_refused(table):
    with pytest.raises(LookupError):
        constant(table, "cii_z_pct", "2031-01-01")
