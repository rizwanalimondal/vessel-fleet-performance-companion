"""Identity checks on the public EU MRV data for 2025: CO2 divided by fuel must be a carbon factor."""
import pandas as pd

mrv = pd.read_csv("data/raw/public/eu_mrv_2025_anon.csv")
print(len(mrv), "ships;", (mrv["fuel_t"] == 0).sum(), "with no fuel;",
      ((mrv["fuel_t"] == 0) & (mrv["co2_t"] > 0)).sum(), "of them with CO2")

burning = mrv[mrv["fuel_t"] > 0].copy()
burning["implied_cf"] = burning["co2_t"] / burning["fuel_t"]
bands = pd.cut(burning["implied_cf"], [0, 2.7495, 3.1135, 3.2065, 100],
               labels=["below LNG (2.750)", "LNG to HFO", "HFO to MGO", "above MGO (3.206)"])
print(bands.value_counts(sort=False).to_string())
print(burning.loc[bands.isin(["below LNG (2.750)", "above MGO (3.206)"]),
                  ["ship_type", "fuel_t", "co2_t", "implied_cf"]].round(3).sort_values("implied_cf").to_string(index=False))
