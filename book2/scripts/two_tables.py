"""In-scope fuel for 2025 as the emissions report and the FuelEU workbook each counted it."""
import duckdb

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    print(con.sql("""
        WITH counted AS (
            SELECT vessel,
                   sum((me_foc_mt + ae_foc_mt + blr_foc_mt) * eu_scope_pct / 100) AS mrv_t,
                   sum((me_foc_mt + ae_foc_mt + blr_foc_mt) * eu_scope_pct / 100) FILTER (
                       WHERE report_id NOT IN (SELECT report_id FROM flags WHERE action = 'exclude')) AS fueleu_t
            FROM reports WHERE year(report_utc) = 2025 GROUP BY vessel)
        SELECT vessel, round(mrv_t, 1) AS mrv_t, round(fueleu_t, 1) AS fueleu_t,
               round(fueleu_t - mrv_t, 1) AS difference_t, round(100 * (fueleu_t / mrv_t - 1), 1) AS difference_pct
        FROM counted WHERE mrv_t > 0 ORDER BY vessel""").df().to_string(index=False))
