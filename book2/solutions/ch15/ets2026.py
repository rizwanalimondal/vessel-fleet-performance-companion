"""Exercise 15.5: the ETS with methane and nitrous oxide counted as CO2 equivalent from 2026."""
import numpy as np
import pandas as pd

from constants import constant, load_constants

CONSTANTS = load_constants("solutions/ch15/files/regulatory_constants.csv")
PROPERTIES = "solutions/ch15/files/fuel_properties.csv"


def ets_co2e(fuel, year, price_eur, properties_path=PROPERTIES, constants=CONSTANTS):
    """Emissions within EU scope counted under the ETS for the year, as CO2 equivalent where the year's
    rules include CH4 and N2O, with the allowances to surrender and their cost."""
    on = f"{year}-07-01"
    p = pd.read_csv(properties_path).set_index("grade").loc[fuel["grade"]].set_axis(fuel.index)
    zero = p["ets_zero_rated"].astype(bool)
    co2 = np.where(zero, 0.0, fuel["mass_t"] * p["cf_t_co2_per_t"])
    other = fuel["mass_t"] * (p["ef_ch4_g_per_g"] * constant(constants, "gwp100_ch4", on)
                              + p["ef_n2o_g_per_g"] * constant(constants, "gwp100_n2o", on))
    covered = constant(constants, "ets_covers_ch4_n2o", on) == 1
    f = fuel.assign(co2_t=co2, co2e_t=co2 + (np.where(zero, 0.0, other) if covered else 0.0))
    f = f[f["year"] == year]
    by_ship = (f[["co2_t", "co2e_t"]].mul(f["scope"], axis=0)).groupby(f["vessel"]).sum()
    share = constant(constants, "eu_ets_surrender_share", on)
    return by_ship.assign(allowances=by_ship["co2e_t"] * share, cost_eur=by_ship["co2e_t"] * share * price_eur)
