"""Exercise 15.6: a FuelEU pool of the seven ships in 2025, and the B30 that would bring it to zero."""
import duckdb
import pandas as pd

from regulations import fuel_properties, fueleu, with_properties

UCOME = pd.DataFrame({"cf_t_co2_per_t": [0.0], "ets_zero_rated": [True], "lcv_mj_kg": [37.2],
                      "wtw_gco2e_mj": [15.0], "source": ["Book 1 Section 8.11, worked case"]},
                     index=pd.Index(["UCOME"], name="grade"))
properties = pd.concat([fuel_properties(), UCOME])

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    fuel = con.sql("SELECT vessel, year, scope, grade, mass_t FROM fuel_use WHERE year = 2025 AND scope > 0").df()
base = fueleu(with_properties(fuel, properties), 2025)
pool = base["balance_tco2e"].sum()
print(base[["energy_gj", "intensity", "balance_tco2e"]].round(1).to_string())
print(f"pool balance {pool:.1f} t CO2e")


def with_b30(fuel, vessel, b30_t):
    """The fuel table with b30_t tonnes of B30 burned in scope by one ship, in place of VLSFO of equal energy."""
    vlsfo_lcv = properties.loc["VLSFO", "lcv_mj_kg"]
    b30_energy = b30_t * (0.7 * vlsfo_lcv + 0.3 * 37.2)
    added = pd.DataFrame({"vessel": vessel, "year": 2025, "scope": 1.0, "grade": ["VLSFO", "UCOME", "VLSFO"],
                          "mass_t": [0.7 * b30_t, 0.3 * b30_t, -b30_energy / vlsfo_lcv]})
    return pd.concat([fuel, added], ignore_index=True)


for vessel in base.index:
    per_tonne = (fueleu(with_properties(with_b30(fuel, vessel, 1000.0), properties), 2025)["balance_tco2e"].sum()
                 - pool) / 1000
    needed = -pool / per_tonne
    check = fueleu(with_properties(with_b30(fuel, vessel, needed), properties), 2025)["balance_tco2e"].sum()
    vlsfo_in_scope = (fuel.loc[(fuel["vessel"] == vessel) & (fuel["grade"] == "VLSFO"), "mass_t"]
                      * fuel.loc[(fuel["vessel"] == vessel) & (fuel["grade"] == "VLSFO"), "scope"]).sum()
    print(f"{vessel:10} {per_tonne:.3f} t CO2e per t of B30; needs {needed:,.0f} t "
          f"(pool then {round(check, 1) + 0.0:.1f}); its in-scope VLSFO {vlsfo_in_scope:,.0f} t")
