"""2025 in-scope fuel from the fuel table beside the two counts of the introductory case and the truth file."""
import duckdb

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    con.sql("CREATE TEMP VIEW truth AS SELECT report_id, me_foc_true FROM 'data/truth/fleet/truth_reports.csv'")
    print(con.sql("""
        WITH tabled AS (SELECT vessel, sum(mass_t * scope) AS table_t FROM fuel_use WHERE year = 2025 GROUP BY vessel),
             counted AS (
                 SELECT r.vessel,
                        sum((r.me_foc_mt + r.ae_foc_mt + r.blr_foc_mt) * r.eu_scope_pct / 100) AS mrv_t,
                        sum((r.me_foc_mt + r.ae_foc_mt + r.blr_foc_mt) * r.eu_scope_pct / 100) FILTER (
                            WHERE r.report_id NOT IN (SELECT report_id FROM flags WHERE action = 'exclude')) AS fueleu_t,
                        sum((t.me_foc_true + r.ae_foc_mt + r.blr_foc_mt) * r.eu_scope_pct / 100) AS truth_t
                 FROM reports AS r JOIN truth AS t USING (report_id)
                 WHERE year(r.report_utc) = 2025 GROUP BY r.vessel)
        SELECT vessel, round(mrv_t, 1) AS mrv_t, round(fueleu_t, 1) AS fueleu_t, round(table_t, 1) AS table_t,
               round(truth_t, 1) AS truth_t, round(100 * (table_t / truth_t - 1), 2) AS table_error_pct
        FROM counted JOIN tabled USING (vessel) WHERE truth_t > 0 ORDER BY vessel""").df().to_string(index=False))
