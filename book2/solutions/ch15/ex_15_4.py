"""Exercise 15.4: 2025 FuelEU balances with the calorific value reported in each noon report."""
import duckdb
import pandas as pd

from regulations import fuel_properties, fueleu, with_properties

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    raw = con.sql("""SELECT u.vessel, u.year, u.scope, u.grade, u.mass_t, r.lcv_mj_kg AS reported_lcv,
                            r.me_fuel = r.ae_fuel AS one_grade
                     FROM fuel_use AS u JOIN reports AS r USING (report_id)""").df()
print("reports burning two grades at once:", int((~raw["one_grade"]).sum()))
in_scope = raw[raw["scope"] > 0]
fuel = with_properties(in_scope, fuel_properties())
default = fueleu(fuel, 2025)

# the same rows with the reported LCV: the energy changes and, with a fixed WtW intensity per MJ, the GHG with it
reported = fuel.assign(energy_mj=fuel["mass_t"] * 1000 * fuel["reported_lcv"])
reported["ghg_g"] = reported["energy_mj"] * fuel["ghg_g"] / fuel["energy_mj"]
measured = fueleu(reported, 2025)

f = fuel[fuel["year"] == 2025]
lcv = (f["reported_lcv"] * f["mass_t"]).groupby(f["vessel"]).sum() / f["mass_t"].groupby(f["vessel"]).sum()
table = pd.DataFrame({"mean_reported_lcv": lcv.round(2),
                      "energy_default_gj": default["energy_gj"].round(0),
                      "energy_reported_gj": measured["energy_gj"].round(0),
                      "balance_default_t": default["balance_tco2e"].round(1),
                      "balance_reported_t": measured["balance_tco2e"].round(1)})
table["change_pct"] = (100 * (table["balance_reported_t"] / table["balance_default_t"] - 1)).round(2)
print(table.to_string())
print(f"default LCV of VLSFO {fuel_properties().loc['VLSFO', 'lcv_mj_kg']} MJ/kg; reported VLSFO LCV in 2025: "
      f"{f.loc[f['grade'] == 'VLSFO', 'reported_lcv'].min():.2f} to {f.loc[f['grade'] == 'VLSFO', 'reported_lcv'].max():.2f}")
