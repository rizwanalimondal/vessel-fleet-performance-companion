"""Exercise 7.2: sea days, distance and main engine fuel by ship and year, checked for MV Fulmar."""
import duckdb
import pandas as pd

con = duckdb.connect()
con.execute("""
    CREATE TABLE reports_v1 AS
    SELECT * FROM read_csv('data/raw/noon_reports.csv', types={'report_utc': 'TIMESTAMP'})
    QUALIFY row_number() OVER (PARTITION BY vessel, report_utc ORDER BY row_id) = 1""")
yearly = con.sql("""
    SELECT vessel, year(report_utc) AS year,
           count(*) FILTER (WHERE report_type = 'NOON') AS sea_days,
           round(sum(distance_og_nm), 0) AS distance_nm,
           round(sum(me_foc_mt), 1) AS me_fuel_t,
           count(*) - count(me_foc_mt) AS me_missing,
           round(sum(me_foc_mt + ae_foc_mt + blr_foc_mt), 2) AS consumed_t,
           count(me_foc_mt + ae_foc_mt + blr_foc_mt) AS consumed_days
    FROM reports_v1
    GROUP BY ALL
    ORDER BY vessel, year""").df()
print(yearly.to_string(index=False))

# the same figure as Listing 3.9 computes it in pandas
reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
ship = reports[reports["vessel"] == "Fulmar"].drop_duplicates(subset=["vessel", "report_utc"])
ship = ship[ship["report_utc"].dt.year == 2024]
consumed = ship["me_foc_mt"] + ship["ae_foc_mt"] + ship["blr_foc_mt"]
print(f"pandas, MV Fulmar 2024: {consumed.count()} days, {consumed.sum():.2f} t consumed, "
      f"{ship['me_foc_mt'].sum():.1f} t main engine")
