"""Exercise 15.7, second part, on the companion extract: total CO2 against the sum of its parts."""
import pandas as pd

mrv = pd.read_csv("data/raw/public/eu_mrv_2025_anon.csv")
parts = ["co2_intra_eu_t", "co2_departing_eu_t", "co2_to_eu_t", "co2_at_berth_t"]
emitting = mrv[mrv["co2_t"] > 0].copy()
emitting["parts_t"] = emitting[parts].sum(axis=1, min_count=1)
emitting["difference_t"] = emitting["co2_t"] - emitting["parts_t"]
emitting["difference_pct"] = 100 * emitting["difference_t"] / emitting["co2_t"]
print(len(emitting), "ships with CO2;", emitting["parts_t"].isna().sum(), "with no parts at all;",
      emitting[parts].isna().any(axis=1).sum(), "with at least one part missing")
bands = pd.cut(emitting["difference_pct"].abs(), [-0.001, 0.001, 0.1, 1, 10, 1000],
               labels=["exact (0.001%)", "to 0.1%", "to 1%", "to 10%", "over 10%"])
print(pd.crosstab(bands, emitting["ship_type"], margins=True).to_string())
off = emitting[emitting["difference_pct"].abs() > 1]
print(f"{len(off)} ships differ by more than 1 per cent: {(off['difference_t'] > 0).sum()} with a total "
      f"above the sum of its parts, {(off['difference_t'] < 0).sum()} below it")
print(off.sort_values("difference_pct")[["ship_type", "co2_t", "parts_t", "difference_pct"] + parts]
      .round(1).tail(5).to_string(index=False))
