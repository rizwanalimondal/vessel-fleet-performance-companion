import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)
log = "read_csv('data/raw/shearwater_voyage_log.csv')"

query = f"""
    SELECT entry, count(*) AS rows, round(sum(me_fuel_t), 1) AS me_fuel_t
    FROM {log}
    WHERE year(date) = 2024
    GROUP BY entry
    ORDER BY rows DESC
"""
print(con.sql(query).df())

query = f"""
    SELECT round(sum(me_fuel_t), 1) AS all_rows,
           round(sum(me_fuel_t) FILTER (WHERE entry = 'NOON'), 1) AS noon_only,
           round(sum(me_fuel_t) FILTER (WHERE entry <> 'PASSAGE TOTAL'), 1) AS daily_rows
    FROM {log}
    WHERE year(date) = 2024
"""
print(con.sql(query).df())
con.execute("""
    CREATE TEMP VIEW passages AS
    SELECT vessel, voyage_id, from_port, to_port,
           min(report_utc) AS departed, max(report_utc) AS arrived,
           count(*) AS reports,
           round(sum(distance_og_nm), 1) AS distance_nm,
           round(sum(me_foc_mt), 2) AS me_fuel_t
    FROM reports
    WHERE report_type IN ('DEPARTURE', 'NOON', 'ARRIVAL')
    GROUP BY vessel, voyage_id, from_port, to_port""")

query = f"""
    SELECT count(*) AS passages,
           count(*) FILTER (WHERE abs(p.me_fuel_t - t.me_fuel_t) > 0.01) AS differ
    FROM passages AS p
    JOIN (SELECT * FROM {log} WHERE entry = 'PASSAGE TOTAL') AS t
      ON t.voyage = p.voyage_id AND t.to_port = p.to_port
    WHERE p.vessel = 'Shearwater'
"""
print(con.sql(query).df())

query = """
    SELECT round(sum(me_foc_mt), 1) AS me_fuel_t
    FROM reports
    WHERE vessel = 'Shearwater' AND year(report_utc) = 2024
"""
print(con.sql(query).df())
