from pathlib import Path

import duckdb

Path("data/fleet.duckdb").unlink(missing_ok=True)
con = duckdb.connect("data/fleet.duckdb")

con.execute("""
    CREATE TABLE ships (
        vessel            VARCHAR PRIMARY KEY,
        prefix            VARCHAR NOT NULL,
        imo               VARCHAR NOT NULL UNIQUE,
        ship_type         VARCHAR NOT NULL,
        dwt               INTEGER,
        shaft_power_meter BOOLEAN NOT NULL
    )""")
con.execute("""
    INSERT INTO ships
    SELECT vessel, prefix, CAST(imo_fictional AS VARCHAR), ship_type, dwt,
           shaft_power_meter = 'yes'
    FROM read_csv('data/raw/fleet/vessel_particulars_fleet.csv')""")
con.execute("""
    CREATE TABLE reports_received AS
    SELECT row_number() OVER (ORDER BY received_utc NULLS LAST, report_id, revision)
               AS receipt_id,
           *
    FROM read_csv('data/raw/fleet/noon_reports_fleet.csv')""")
con.execute("ALTER TABLE reports_received ADD PRIMARY KEY (receipt_id)")

con.execute("""
    CREATE TABLE bunkers AS
    SELECT * FROM read_csv('data/raw/fleet/bunker_log_fleet.csv')""")
con.execute("""
    CREATE TABLE flags AS
    SELECT * FROM read_csv('data/clean/flags_fleet.csv')""")
con.execute("""
    CREATE VIEW reports AS
    WITH latest AS (
        SELECT * EXCLUDE (receipt_id)
        FROM reports_received
        QUALIFY row_number() OVER (PARTITION BY report_id
                                   ORDER BY revision DESC, received_utc DESC NULLS LAST) = 1
    )
    SELECT * FROM latest
    QUALIFY row_number() OVER (PARTITION BY vessel, report_utc
                               ORDER BY received_utc DESC NULLS LAST) = 1""")

for table in ["ships", "reports_received", "reports", "bunkers", "flags"]:
    count = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    print(f"{table:17} {count:6}")
con.close()
