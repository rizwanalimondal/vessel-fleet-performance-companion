import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)

query = """
    SELECT report_utc, report_type, speed_og_kn, me_foc_mt, rob_mt
    FROM reports
    WHERE vessel = 'Puffin'
      AND report_utc >= '2024-01-01' AND report_utc < '2024-01-06'
    ORDER BY report_utc
"""
print(con.sql(query).df())

query = """
    SELECT vessel, report_type, count(*) AS reports, round(avg(steaming_hours), 1) AS mean_hours
    FROM reports
    WHERE vessel IN ('Shearwater', 'Guillemot')
    GROUP BY vessel, report_type
    ORDER BY vessel, reports DESC
"""
print(con.sql(query).df())
