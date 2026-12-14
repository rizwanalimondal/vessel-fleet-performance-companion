"""Exercise 13.6: daily CO2 of a noon report, each engine with its own fuel's conversion factor."""
import pandas as pd

CF = pd.read_csv("reference/fuel_properties.csv").set_index("grade")["cf_t_co2_per_t"]


def daily_co2(reports, factors=CF):
    """Tonnes of CO2 from main and auxiliary engines, each at the factor of the fuel it burned."""
    return (reports["me_foc_mt"] * reports["me_fuel"].map(factors)
            + reports["ae_foc_mt"] * reports["ae_fuel"].map(factors))
