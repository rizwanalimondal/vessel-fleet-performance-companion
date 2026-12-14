"""Exercise 13.6: an illustration of a typical first draft, written for this answer to stand in for
the reader's own assistant. It looks up one factor, from the main engine's fuel, for the whole day."""
import pandas as pd

CF = pd.read_csv("reference/fuel_properties.csv").set_index("grade")["cf_t_co2_per_t"]


def daily_co2(reports, factors=CF):
    total_fuel = reports["me_foc_mt"] + reports["ae_foc_mt"]
    return total_fuel * reports["me_fuel"].map(factors)
