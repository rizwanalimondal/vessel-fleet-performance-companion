"""Exercise 14.3: the longest interval between consecutive reports of each portal ship in 2025."""
import duckdb

PORTAL = ["Albatross", "Guillemot", "Kittiwake", "Puffin", "Shearwater", "Skua"]   # the ships in the daily files
con = duckdb.connect("data/fleet.duckdb", read_only=True)
print(con.sql("""
    WITH gaps AS (
        SELECT r.vessel, r.report_utc, r.report_type,
               lag(r.report_utc) OVER (PARTITION BY r.vessel ORDER BY r.report_utc) AS previous,
               lag(r.report_type) OVER (PARTITION BY r.vessel ORDER BY r.report_utc) AS previous_type
        FROM reports AS r
        WHERE list_contains($ships, r.vessel)
    ),
    hours AS (
        SELECT *, date_diff('minute', previous, report_utc) / 60.0 AS gap_h
        FROM gaps WHERE year(report_utc) = 2025 AND previous IS NOT NULL
    )
    SELECT vessel, count(*) AS intervals,
           round(quantile_cont(gap_h, 0.5), 1) AS median_h,
           round(quantile_cont(gap_h, 0.99), 1) AS p99_h,
           round(max(gap_h), 1) AS longest_h,
           arg_max(previous_type || ' to ' || report_type, gap_h) AS longest_between,
           CAST(arg_max(previous, gap_h) AS DATE) AS longest_from
    FROM hours GROUP BY vessel ORDER BY vessel""", params={"ships": PORTAL}).df().to_string(index=False))

# what a 06:00 run sees: the age of each ship's latest report received by then, every morning of 2025
print(con.sql("""
    WITH mornings AS (SELECT unnest(generate_series(TIMESTAMP '2025-01-01 06:00', TIMESTAMP '2025-12-31 06:00',
                                                    INTERVAL 1 DAY)) AS run),
    ages AS (
        SELECT m.run, r.vessel, date_diff('minute', max(r.report_utc), m.run) / 60.0 AS age_h
        FROM mornings AS m JOIN reports AS r ON r.received_utc <= m.run
        WHERE list_contains($ships, r.vessel)
        GROUP BY m.run, r.vessel
    )
    SELECT vessel, round(median(age_h), 1) AS median_age_h, round(quantile_cont(age_h, 0.99), 1) AS p99_age_h,
           round(max(age_h), 1) AS max_age_h
    FROM ages GROUP BY vessel ORDER BY vessel""", params={"ships": PORTAL}).df().to_string(index=False))
