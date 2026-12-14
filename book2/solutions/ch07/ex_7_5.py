"""Exercise 7.5: the noon-period means of Listing 4.6 with an ASOF JOIN in DuckDB."""
import duckdb

con = duckdb.connect("data/fleet.duckdb")
con.execute("""
    CREATE OR REPLACE TABLE logger_shearwater AS
    SELECT * REPLACE (CAST(timestamp AS TIMESTAMP) AS timestamp)
    FROM read_parquet('data/raw/fleet/logger/shearwater_logger_5min.parquet')""")
print(con.execute("SELECT count(*), min(timestamp), max(timestamp) FROM logger_shearwater").fetchall()[0])

con.execute("""
    CREATE OR REPLACE TEMP VIEW windows AS
    WITH ship AS (
        SELECT report_id, report_utc FROM reports_received
        WHERE vessel = 'Shearwater'
        QUALIFY row_number() OVER (PARTITION BY report_id ORDER BY revision DESC) = 1
    )
    SELECT s.report_id,
           count(l.shaft_power_kw) AS samples,
           avg(l.shaft_power_kw) AS power_kw,
           avg(l.stw_kn) AS stw_kn,
           avg(l.stw_kn ^ 3) / avg(l.stw_kn) ^ 3 AS cube_ratio
    FROM logger_shearwater AS l
    ASOF JOIN ship AS s ON l.timestamp <= s.report_utc
    GROUP BY s.report_id""")
result = con.sql("""
    WITH ship AS (
        SELECT * FROM reports_received
        WHERE vessel = 'Shearwater'
        QUALIFY row_number() OVER (PARTITION BY report_id ORDER BY revision DESC) = 1
    )
    SELECT count(*) AS days,
           round(median(w.power_kw / r.shaft_power_kw), 4) AS median_ratio,
           round(avg(w.cube_ratio), 4) AS mean_cube_ratio,
           round(max(w.cube_ratio), 4) AS max_cube_ratio
    FROM windows AS w
    JOIN ship AS r USING (report_id)
    WHERE r.report_type = 'NOON' AND r.steaming_hours >= 23
      AND w.samples >= 250 AND r.shaft_power_kw > 0""").df()
print(result.to_string(index=False))
con.close()
