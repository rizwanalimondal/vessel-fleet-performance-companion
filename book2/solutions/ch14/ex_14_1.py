"""Exercise 14.1: the run of 24 April repeated, after pipeline_april.py has been run."""
import logging
from datetime import datetime

import duckdb

import pipeline

logging.basicConfig(filename="logs/pipeline.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
code = pipeline.run(datetime(2026, 4, 24, 6))
con = duckdb.connect(pipeline.DATABASE, read_only=True)
print("exit code", code)
print(con.sql("""SELECT CAST(as_of AS DATE) AS run, status, files, new_reports, data_to
                 FROM runs WHERE as_of = '2026-04-24 06:00' ORDER BY run_utc""").df().to_string(index=False))
print(con.execute("SELECT count(*) FROM received").fetchall()[0][0], "reports stored,",
      con.execute("SELECT count(*) FROM files").fetchall()[0][0], "files recorded")
