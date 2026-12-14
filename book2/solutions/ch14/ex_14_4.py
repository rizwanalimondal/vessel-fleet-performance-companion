"""Exercise 14.4: April replayed with the check of 36 hours without a file."""
import logging
import shutil
from datetime import datetime, time
from pathlib import Path

import duckdb

import pipeline
import pipeline36
from delivery import april, deliver

for folder in ["data/incoming", "data/work", "logs"]:
    shutil.rmtree(folder, ignore_errors=True)
    Path(folder).mkdir(parents=True)
logging.basicConfig(filename="logs/pipeline.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
for day in april():
    deliver(day)
    pipeline36.run(datetime.combine(day, time(6)))

con = duckdb.connect(pipeline.DATABASE, read_only=True)
print(con.sql("""SELECT CAST(as_of AS DATE) AS run, status, files, message FROM runs
                 WHERE as_of BETWEEN '2026-04-12' AND '2026-04-17' ORDER BY as_of""").df().to_string(index=False))
