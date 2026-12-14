"""One fuel table for every regulation: each report's fuel by consumer and grade, with its EU scope (Chapter 15)."""
import duckdb

SQL = """
CREATE OR REPLACE TABLE fuel_use AS
WITH tank AS (SELECT report_id,
                     lag(rob_mt) OVER (PARTITION BY vessel ORDER BY report_utc) + bunkered_mt - rob_mt AS tank_mt
              FROM fuel_balance),
     wrong AS (SELECT DISTINCT report_id FROM flags WHERE rule = 'fuel_range'),
     me AS (SELECT r.report_id,
                   CASE WHEN r.me_foc_mt IS NULL OR w.report_id IS NOT NULL
                        THEN t.tank_mt - r.ae_foc_mt - r.blr_foc_mt ELSE r.me_foc_mt END AS mass_t,
                   CASE WHEN r.me_foc_mt IS NULL THEN 'tank: missing'
                        WHEN w.report_id IS NOT NULL THEN 'tank: out of range'
                        ELSE 'reported' END AS source
            FROM reports AS r LEFT JOIN tank AS t USING (report_id) LEFT JOIN wrong AS w USING (report_id))
SELECT r.report_id, r.vessel, r.report_utc, year(r.report_utc) AS year, r.report_type,
       r.eu_scope_pct / 100 AS scope, u.consumer, u.grade, u.mass_t, u.source
FROM reports AS r
JOIN (SELECT me.report_id, 'ME' AS consumer, x.me_fuel AS grade, me.mass_t, me.source
      FROM me JOIN reports AS x USING (report_id)
      UNION ALL SELECT report_id, 'AE', ae_fuel, ae_foc_mt, 'reported' FROM reports
      UNION ALL SELECT report_id, 'BLR', ae_fuel, blr_foc_mt, 'reported' FROM reports) AS u USING (report_id)
WHERE u.mass_t IS NULL OR u.mass_t > 0;

CREATE OR REPLACE TABLE distance_run AS
SELECT r.report_id, r.vessel, year(r.report_utc) AS year,
       CASE WHEN f.report_id IS NULL THEN r.distance_og_nm ELSE r.speed_og_kn * r.steaming_hours END AS distance_nm,
       CASE WHEN f.report_id IS NULL THEN 'reported' ELSE 'speed x hours' END AS source
FROM reports AS r
LEFT JOIN (SELECT DISTINCT report_id FROM flags WHERE rule = 'sog_vs_distance') AS f USING (report_id)
"""

if __name__ == "__main__":
    with duckdb.connect("data/fleet.duckdb") as con:
        con.sql(SQL)
        print(con.sql("""SELECT source, count(*) AS rows, round(sum(mass_t), 1) AS mass_t
                         FROM fuel_use GROUP BY source ORDER BY source""").df().to_string(index=False))
        print(con.sql("SELECT count(*) FROM fuel_use WHERE mass_t IS NULL").fetchall()[0][0], "rows without a mass")
        print(con.sql("SELECT source, count(*) AS reports FROM distance_run GROUP BY source ORDER BY source").df()
              .to_string(index=False))
