import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)

query = """
    SELECT s.ship_type, count(*) AS sea_days, round(avg(r.speed_og_kn), 2) AS mean_sog_kn
    FROM reports AS r
    JOIN ships AS s ON s.vessel = r.vessel
    WHERE r.report_type = 'NOON'
    GROUP BY s.ship_type
    ORDER BY sea_days DESC
"""
print(con.sql(query).df())

query = """
    SELECT count(*) AS orphans
    FROM reports AS r
    LEFT JOIN ships AS s ON s.vessel = r.vessel
    WHERE s.vessel IS NULL
"""
print(con.sql(query).df())

query = """
    SELECT r.vessel, count(*) AS usable
    FROM reports AS r
    WHERE r.report_type = 'NOON'
      AND NOT EXISTS (
          SELECT 1 FROM flags AS f
          WHERE f.report_id = r.report_id
            AND f.action = 'exclude'
            AND list_has_any(string_split(f.columns, ' '),
                             ['speed_tw_kn', 'shaft_power_kw', 'draft_fwd_m',
                              'draft_aft_m', 'condition']))
    GROUP BY r.vessel
    ORDER BY r.vessel
"""
print(con.sql(query).df())
