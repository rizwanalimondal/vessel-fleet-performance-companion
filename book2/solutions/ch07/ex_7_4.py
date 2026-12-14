"""Exercise 7.4: a view at the grain of one ship and one calendar month."""
import duckdb

con = duckdb.connect("data/fleet.duckdb")
con.execute("""
    CREATE OR REPLACE VIEW monthly AS
    WITH blocked AS (
        SELECT DISTINCT report_id
        FROM flags
        WHERE action = 'exclude'
          AND list_has_any(string_split(columns, ' '),
                           ['speed_tw_kn', 'shaft_power_kw', 'draft_fwd_m', 'draft_aft_m', 'condition'])
    )
    SELECT r.vessel,
           date_trunc('month', r.report_utc) AS month,
           count(*) AS sea_days,
           round(sum(r.distance_og_nm), 0) AS distance_nm,
           round(sum(r.me_foc_mt), 1) AS me_fuel_t,
           count(b.report_id) AS blocked
    FROM reports AS r
    LEFT JOIN blocked AS b USING (report_id)
    WHERE r.report_type = 'NOON'
    GROUP BY ALL""")

print(con.execute("SELECT count(*), sum(sea_days), sum(blocked) FROM monthly").fetchall()[0])
worst = con.sql("""
    SELECT vessel, strftime(month, '%Y-%m') AS month, sea_days, blocked,
           round(100 * blocked / sea_days, 1) AS blocked_pct
    FROM monthly
    WHERE sea_days >= 10
    ORDER BY blocked_pct DESC, vessel
    LIMIT 5""").df()
print(worst.to_string(index=False))
reasons = con.sql("""
    SELECT f.rule, count(*) AS reports
    FROM flags AS f JOIN reports AS r USING (report_id)
    WHERE r.vessel = $vessel AND strftime(r.report_utc, '%Y-%m') = $month AND f.action = 'exclude'
    GROUP BY f.rule ORDER BY reports DESC""",
    params={"vessel": worst.loc[0, "vessel"], "month": worst.loc[0, "month"]}).df()
print(reasons.to_string(index=False))
con.close()
