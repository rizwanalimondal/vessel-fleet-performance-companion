import duckdb

con = duckdb.connect("data/fleet.duckdb")
con.execute("""
    CREATE OR REPLACE VIEW fuel_balance AS
    WITH credited AS (
        SELECT r.report_id, sum(b.bdn_qty_mt) AS bunkered_mt
        FROM bunkers AS b
        ASOF JOIN (SELECT vessel, report_smt, report_id
                   FROM reports
                   WHERE report_type IN ('PORT', 'DEPARTURE')) AS r
          ON b.vessel = r.vessel AND b.stem_date <= r.report_smt
        GROUP BY r.report_id
    )
    SELECT r.vessel, r.report_id, r.revision, r.report_utc, r.report_type, r.rob_mt,
           coalesce(c.bunkered_mt, 0) AS bunkered_mt,
           r.me_foc_mt + r.ae_foc_mt + r.blr_foc_mt AS consumed_mt,
           (lag(r.rob_mt) OVER (PARTITION BY r.vessel ORDER BY r.report_utc)
                + coalesce(c.bunkered_mt, 0) - r.rob_mt)
               - (r.me_foc_mt + r.ae_foc_mt + r.blr_foc_mt) AS gap_mt
    FROM reports AS r
    LEFT JOIN credited AS c USING (report_id)""")

query = """
    SELECT vessel,
           count(*) FILTER (WHERE abs(gap_mt) > 10 AND bunkered_mt = 0) AS large_gaps,
           count(*) FILTER (WHERE bunkered_mt > 0) AS bunker_reports,
           round(sum(gap_mt) FILTER (WHERE bunkered_mt = 0 AND abs(gap_mt) <= 10), 1) AS drift_mt
    FROM fuel_balance
    GROUP BY vessel
    ORDER BY vessel
"""
print(con.sql(query).df())
con.close()
