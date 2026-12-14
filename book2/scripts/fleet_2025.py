"""The companion fleet's 2025 CII, EU ETS and FuelEU figures, all from the one fuel table."""
import duckdb
import pandas as pd

from regulations import cii, ets, fuel_properties, fueleu, with_properties

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    fuel = con.sql("SELECT vessel, year, scope, grade, mass_t FROM fuel_use").df()
    distance = con.sql("SELECT vessel, sum(distance_nm) AS nm FROM distance_run WHERE year = 2025 GROUP BY vessel"
                       ).df().set_index("vessel")["nm"]
ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv").set_index("vessel")
parameters = pd.read_csv("reference/cii_parameters.csv").set_index("ship_type")

fuel = with_properties(fuel, fuel_properties())
carbon = cii(fuel, distance, ships, parameters, 2025)
trading = ets(fuel, 2025, price_eur=80)
fuel_eu = fueleu(fuel[fuel["scope"] > 0], 2025)

table = carbon[["attained", "rating"]].join(trading[["co2_in_scope_t", "cost_eur"]]).join(
    fuel_eu[["intensity", "balance_tco2e", "penalty_eur"]])
print(table.round({"attained": 2, "co2_in_scope_t": 0, "cost_eur": -3, "intensity": 2,
                   "balance_tco2e": 0, "penalty_eur": -3}).to_string())
table.to_csv("results/regulatory_2025.csv")
