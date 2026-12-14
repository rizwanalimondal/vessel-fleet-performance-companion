"""The pipeline run every morning of April 2026, against the same deliveries as the batch file."""
import logging
import shutil
from datetime import datetime, time
from pathlib import Path

import duckdb

import pipeline
from delivery import april, deliver

for folder in ["data/incoming", "data/work", "results", "logs"]:
    shutil.rmtree(folder, ignore_errors=True)
    Path(folder).mkdir(parents=True)
logging.basicConfig(filename="logs/pipeline.log", level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")

for day in april():
    deliver(day)
    pipeline.run(datetime.combine(day, time(6)))

con = duckdb.connect(pipeline.DATABASE, read_only=True)
print(con.sql("""SELECT CAST(as_of AS DATE) AS run, status, files, new_reports, data_to, CASE WHEN message = '' THEN 0
                        ELSE length(message) - length(replace(message, ',', '')) + 1 END AS stale_ships
                 FROM runs WHERE as_of BETWEEN '2026-04-12' AND '2026-04-25' ORDER BY as_of""").df().to_string(index=False))
print(con.execute("SELECT count(*) FROM received").fetchall()[0][0], "reports stored")
