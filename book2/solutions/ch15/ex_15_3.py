"""Exercise 15.3: VLSFO at the light fuel oil factor, 3.151, against the heavy fuel oil factor, 3.114."""
import duckdb
import pandas as pd

from regulations import ets, fuel_properties, fueleu, with_properties

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    raw = con.sql("SELECT vessel, year, scope, grade, mass_t FROM fuel_use").df()

results = {}
for label, cf in [("3.114", 3.114), ("3.151", 3.151)]:
    properties = fuel_properties()
    properties.loc["VLSFO", "cf_t_co2_per_t"] = cf          # the file itself is not changed
    fuel = with_properties(raw, properties)
    trading = ets(fuel, 2025, price_eur=80)
    balance = fueleu(fuel[fuel["scope"] > 0], 2025)["balance_tco2e"]
    results[label] = trading[["co2_in_scope_t", "cost_eur"]].join(balance)
table = pd.concat(results, axis=1)
table[("change", "cost_eur")] = table[("3.151", "cost_eur")] - table[("3.114", "cost_eur")]
table[("change", "cost_pct")] = 100 * table[("change", "cost_eur")] / table[("3.114", "cost_eur")]
table[("change", "balance_t")] = table[("3.151", "balance_tco2e")] - table[("3.114", "balance_tco2e")]
print(table.drop(columns=[("3.114", "co2_in_scope_t"), ("3.151", "co2_in_scope_t")])
      .round({("3.114", "cost_eur"): 0, ("3.151", "cost_eur"): 0, ("3.114", "balance_tco2e"): 1,
              ("3.151", "balance_tco2e"): 1, ("change", "cost_eur"): 0, ("change", "cost_pct"): 2,
              ("change", "balance_t"): 1}).to_string())
print("fleet change in ETS cost:", round(table[("change", "cost_eur")].sum()), "EUR")
