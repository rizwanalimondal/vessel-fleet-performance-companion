"""The regulatory module against the worked examples of Book 1, Chapter 8."""
import pandas as pd
import pytest

from regulations import cii, ets, fueleu, fueleu_target, required_cii, rating, with_properties

# Section 8.11 counts VLSFO in the HFO class; UCOME meets the criteria for zero-rating under the ETS.
CASE = pd.DataFrame({"cf_t_co2_per_t": [3.114, 0.0], "ets_zero_rated": [False, True],
                     "lcv_mj_kg": [41.0, 37.2], "wtw_gco2e_mj": [91.6, 15.0]},
                    index=pd.Index(["VLSFO", "UCOME"], name="grade"))
PER_NM = 120 / (18 * 24)


@pytest.fixture
def alpha():
    """Vessel Alpha's year of 2026 as a fuel table: four legs and the fuel at berth."""
    legs = [(3_400 * 5 * PER_NM, 0.0), (10_000 * PER_NM, 1.0), (83_000 * PER_NM, 0.5), (160, 1.0)]
    return with_properties(pd.DataFrame({"vessel": "Alpha", "year": 2026, "grade": "VLSFO",
                                         "mass_t": [m for m, _ in legs], "scope": [s for _, s in legs]}), CASE)


@pytest.fixture
def beta():
    """Vessel Beta's in-scope B30, 30 per cent UCOME by mass, delivering Alpha's in-scope energy."""
    mass = 593_090_000 / 1000 / (0.3 * 37.2 + 0.7 * 41.0)
    return with_properties(pd.DataFrame({"vessel": "Beta", "year": 2026, "grade": ["VLSFO", "UCOME"],
                                         "mass_t": [0.7 * mass, 0.3 * mass], "scope": 1.0}), CASE)


def test_alpha_ets(alpha):
    result = ets(alpha, 2026, price_eur=85).loc["Alpha"]
    assert result["co2_in_scope_t"] / 3.114 == pytest.approx(14_466, rel=0.001)
    assert result["cost_eur"] == pytest.approx(3.83e6, rel=0.01)


def test_alpha_fueleu(alpha):
    result = fueleu(alpha, 2026).loc["Alpha"]
    assert result["energy_gj"] == pytest.approx(593_090, rel=0.001)
    assert result["balance_tco2e"] == pytest.approx(-1_342, rel=0.01)
    assert result["penalty_eur"] == pytest.approx(858_000, rel=0.01)
    assert fueleu(alpha, 2026, consecutive=2).loc["Alpha", "penalty_eur"] == pytest.approx(944_000, rel=0.01)


def test_beta(beta):
    assert beta["mass_t"].sum() == pytest.approx(14_880, rel=0.001)
    assert ets(beta, 2026, price_eur=85).loc["Beta", "cost_eur"] == pytest.approx(2.76e6, rel=0.01)
    result = fueleu(beta, 2026).loc["Beta"]
    assert result["intensity"] == pytest.approx(70.2, abs=0.05)
    assert result["balance_tco2e"] == pytest.approx(11_350, rel=0.01)
    assert result["penalty_eur"] == 0


def test_fueleu_limits():
    limits = {2025: 89.3368, 2030: 85.6904, 2035: 77.9418, 2040: 62.9004, 2045: 34.6408, 2050: 18.2320}
    assert {year: round(fueleu_target(year), 4) for year in limits} == limits


def test_required_cii_of_section_8_3_5():
    assert required_cii(4745, 0.622, 81_800, 9) == pytest.approx(3.798, abs=0.001)
    assert required_cii(5247, 0.610, 49_900, 9) == pytest.approx(6.503, abs=0.001)
    assert required_cii(1984, 0.489, 52_300, 9) == pytest.approx(8.897, abs=0.001)


def test_ratings_of_section_8_3_5():
    bulk, tanker, container = (0.86, 0.94, 1.06, 1.18), (0.82, 0.93, 1.08, 1.28), (0.83, 0.94, 1.07, 1.19)
    assert [rating(1.028, bulk), rating(0.843, tanker), rating(1.086, container)] == ["C", "B", "D"]
    assert rating(0.86, bulk) == "B"


def test_cii_uses_all_fuel_whatever_its_scope(alpha):
    ships = pd.DataFrame({"ship_type": ["Container ship"], "dwt": [150_000]}, index=["Alpha"])
    parameters = pd.read_csv("reference/cii_parameters.csv").set_index("ship_type")
    result = cii(alpha, {"Alpha": 5 * 22_000}, ships, parameters, 2026).loc["Alpha"]
    assert result["attained"] == pytest.approx(alpha["co2_t"].sum() * 1e6 / (150_000 * 110_000))
