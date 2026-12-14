"""The portal's daily files for April 2026: one CSV per day of receipt (Chapter 14)."""
from pathlib import Path

import duckdb

out = Path("data/raw/portal_daily")
out.mkdir(parents=True, exist_ok=True)
con = duckdb.connect("data/fleet.duckdb", read_only=True)
for day in con.sql("""SELECT DISTINCT CAST(received_utc AS DATE) AS d FROM reports_received
                      WHERE received_utc >= '2026-04-01' AND received_utc < '2026-05-01'
                      ORDER BY d""").fetchall():
    con.sql(f"""SELECT * EXCLUDE (receipt_id) FROM reports_received
                WHERE CAST(received_utc AS DATE) = DATE '{day[0]}'
                ORDER BY received_utc""").df().to_csv(out / f"fleet_{day[0]}.csv", index=False)
