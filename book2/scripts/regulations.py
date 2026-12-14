"""CII, EU ETS and FuelEU Maritime from one fuel table (Chapter 15).

Every function takes the fuel table, or a part of it, with the columns vessel, year, scope, grade and mass_t,
and reads its factors from the files in reference/. Only CO2 is counted under the ETS.
"""
import numpy as np
import pandas as pd

from constants import constant, load_constants

CONSTANTS = load_constants()


def fuel_properties(path="reference/fuel_properties.csv"):
    return pd.read_csv(path).set_index("grade")


def with_properties(fuel, properties):
    """The fuel table with each row's CO2 under MRV and the ETS, and its energy, added."""
    missing = sorted(set(fuel["grade"]) - set(properties.index))
    if missing:
        raise KeyError(f"no properties for grades {missing}")
    p = properties.loc[fuel["grade"]].set_axis(fuel.index)
    return fuel.assign(co2_t=fuel["mass_t"] * p["cf_t_co2_per_t"],
                       ets_co2_t=np.where(p["ets_zero_rated"], 0.0, fuel["mass_t"] * p["cf_t_co2_per_t"]),
                       energy_mj=fuel["mass_t"] * 1000 * p["lcv_mj_kg"],
                       ghg_g=fuel["mass_t"] * 1000 * p["lcv_mj_kg"] * p["wtw_gco2e_mj"])


# --- CII -----------------------------------------------------------------------------------------------
def required_cii(a, c, capacity, z_pct):
    """Required annual CII: the reference line a * capacity^-c, reduced by Z per cent."""
    return a * capacity ** -c * (1 - z_pct / 100)


def rating(ratio, d):
    """Rating A to E from attained/required and the four boundaries d1 to d4."""
    return "ABCDE"[int(np.searchsorted(d, ratio, side="right"))]


def cii(fuel, distance_nm, ships, parameters, year):
    """Attained AER, required CII and rating for each ship in one year. All fuel counts, whatever its scope."""
    rows = []
    for vessel, f in fuel[fuel["year"] == year].groupby("vessel"):
        ship = ships.loc[vessel]
        p = parameters.loc[ship["ship_type"]]
        capacity = ship[p["capacity"]]
        attained = f["co2_t"].sum() * 1e6 / (capacity * distance_nm[vessel])
        required = required_cii(p["a"], p["c"], capacity, constant(CONSTANTS, "cii_z_pct", f"{year}-07-01"))
        ratio = attained / required
        rows.append({"vessel": vessel, "attained": attained, "required": required, "ratio": ratio,
                     "rating": rating(ratio, p[["d1", "d2", "d3", "d4"]].astype(float).to_numpy())})
    return pd.DataFrame(rows).set_index("vessel")


# --- EU ETS --------------------------------------------------------------------------------------------
def ets(fuel, year, price_eur):
    """CO2 within EU scope, the share to be surrendered for the year, and its cost at a given price."""
    f = fuel[fuel["year"] == year]
    co2 = (f["ets_co2_t"] * f["scope"]).groupby(f["vessel"]).sum()
    share = constant(CONSTANTS, "eu_ets_surrender_share", f"{year}-07-01")
    return pd.DataFrame({"co2_in_scope_t": co2, "allowances": co2 * share, "cost_eur": co2 * share * price_eur})


# --- FuelEU Maritime -----------------------------------------------------------------------------------
def fueleu_target(year):
    reference = constant(CONSTANTS, "fueleu_reference_gco2e_mj", f"{year}-07-01")
    return reference * (1 - constant(CONSTANTS, "fueleu_reduction_pct", f"{year}-07-01") / 100)


def compliance_balance(target, actual, energy_mj):
    """Compliance balance in grams of CO2e: positive is a surplus, negative a deficit."""
    return (target - actual) * energy_mj


def fueleu_penalty(cb_g, actual, consecutive, year):
    """Penalty in euros for a deficit not covered by pooling or borrowing; nothing for a surplus."""
    if cb_g >= 0:
        return 0.0
    per_t = constant(CONSTANTS, "fueleu_penalty_eur_per_t", f"{year}-07-01")
    mj_per_t = constant(CONSTANTS, "fueleu_vlsfo_mj_per_t", f"{year}-07-01")
    return -cb_g / (actual * mj_per_t) * per_t * (1 + (consecutive - 1) / 10)


def fueleu(fuel, year, consecutive=1):
    """In-scope energy, GHG intensity, compliance balance and stand-alone penalty for each ship."""
    f = fuel[fuel["year"] == year]
    energy = (f["energy_mj"] * f["scope"]).groupby(f["vessel"]).sum()
    intensity = (f["ghg_g"] * f["scope"]).groupby(f["vessel"]).sum() / energy
    target = fueleu_target(year)
    cb = compliance_balance(target, intensity, energy)
    penalty = [fueleu_penalty(b, a, consecutive, year) for b, a in zip(cb, intensity)]
    return pd.DataFrame({"energy_gj": energy / 1000, "intensity": intensity, "target": target,
                         "balance_tco2e": cb / 1e6, "penalty_eur": penalty}, index=energy.index)
