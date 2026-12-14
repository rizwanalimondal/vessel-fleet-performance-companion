"""Exercise 15.5: 2025 under its own rules and 2026 with methane and nitrous oxide."""
import duckdb

from ets2026 import ets_co2e
from regulations import ets, fuel_properties, with_properties

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    fuel = con.sql("SELECT vessel, year, scope, grade, mass_t FROM fuel_use").df()

check = ets(with_properties(fuel, fuel_properties()), 2025, 80)["cost_eur"]
same = ets_co2e(fuel, 2025, 80)["cost_eur"]
print("2025: same cost as Listing 15.4's ets:", bool((check - same).abs().max() < 0.01))
year_2026 = ets_co2e(fuel, 2026, 80)
year_2026["uplift_pct"] = 100 * (year_2026["co2e_t"] / year_2026["co2_t"] - 1)
print("2026, January to June:")
print(year_2026.round({"co2_t": 0, "co2e_t": 0, "allowances": 0, "cost_eur": -2, "uplift_pct": 2}).to_string())
