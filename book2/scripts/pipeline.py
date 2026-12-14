"""The daily run: load every new file, summarise, check freshness, record the run (Chapter 14)."""
import hashlib
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

INCOMING = Path("data/incoming")
DATABASE = "data/work/pipeline.duckdb"
SUMMARY = Path("results/summary.csv")
REQUIRED = ["report_id", "revision", "received_utc", "vessel", "report_type", "report_utc", "report_smt",
            "me_foc_mt"]
MAX_AGE_H = 48

log = logging.getLogger("pipeline")


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def code_version():
    """The Git commit of the code that is running, or 'unknown' outside a repository."""
    try:
        done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True)
        return done.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def setup(con):
    con.sql("""CREATE TABLE IF NOT EXISTS files (name VARCHAR PRIMARY KEY, sha256 VARCHAR,
               rows INTEGER, loaded_utc TIMESTAMP)""")
    con.sql("""CREATE TABLE IF NOT EXISTS runs (run_utc TIMESTAMP, as_of TIMESTAMP, status VARCHAR,
               files INTEGER, new_reports INTEGER, data_to TIMESTAMP, code_version VARCHAR, message VARCHAR)""")


def load_new_files(con):
    """Load each file not loaded before, all of it or none of it. Returns (files, new reports)."""
    files = reports = 0
    for path in sorted(INCOMING.glob("fleet_*.csv")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        known = con.execute("SELECT sha256 FROM files WHERE name = ?", [path.name]).fetchall()
        if known:
            if known[0][0] != digest:
                raise ValueError(f"{path.name} has changed since it was loaded")
            continue
        new = pd.read_csv(path)
        missing = sorted(set(REQUIRED) - set(new.columns))
        if missing:
            raise ValueError(f"{path.name} lacks columns {missing}")
        for column in ["received_utc", "report_utc", "report_smt"]:
            new[column] = pd.to_datetime(new[column])
        con.begin()
        try:
            con.sql("CREATE TABLE IF NOT EXISTS received AS SELECT * FROM new LIMIT 0")
            before = con.execute("SELECT count(*) FROM received").fetchall()[0][0]
            con.sql("""INSERT INTO received BY NAME
                       SELECT n.* FROM new AS n ANTI JOIN received USING (report_id, revision)""")
            added = con.execute("SELECT count(*) FROM received").fetchall()[0][0] - before
            con.execute("INSERT INTO files VALUES (?, ?, ?, ?)", [path.name, digest, len(new), utc_now()])
            con.commit()
        except Exception:
            con.rollback()
            raise
        files, reports = files + 1, reports + added
    return files, reports


def summarise(con, as_of):
    """Each ship's latest report of any kind, and its mean main-engine fuel over its last seven noon reports."""
    summary = con.execute("""
        WITH latest AS (SELECT * FROM received WHERE received_utc <= ?
                        QUALIFY row_number() OVER (PARTITION BY report_id ORDER BY revision DESC) = 1),
             noon AS (SELECT vessel, me_foc_mt FROM latest WHERE report_type = 'NOON'
                      QUALIFY row_number() OVER (PARTITION BY vessel ORDER BY report_utc DESC) <= 7)
        SELECT vessel, max(report_utc) AS data_to,
               (SELECT round(avg(me_foc_mt), 1) FROM noon WHERE noon.vessel = latest.vessel) AS me_foc_7d
        FROM latest GROUP BY vessel ORDER BY vessel""", [as_of]).df()
    summary["age_h"] = ((as_of - summary["data_to"]).dt.total_seconds() / 3600).round()
    summary["as_of"] = as_of
    return summary


def write_atomically(table, path):
    """Write to a temporary file, then put it in place in one step, so no reader sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    table.to_csv(temporary, index=False)
    os.replace(temporary, path)


def run(as_of):
    con = duckdb.connect(DATABASE)
    setup(con)
    status, message, files, reports = "ok", "", 0, 0
    try:
        files, reports = load_new_files(con)
        summary = summarise(con, as_of)
        write_atomically(summary, SUMMARY)
        stale = summary[summary["age_h"] > MAX_AGE_H]
        if len(stale):
            status = "stale"
            message = "no report for over 48 h: " + ", ".join(stale["vessel"])
    except Exception as error:
        status, message = "failed", f"{type(error).__name__}: {error}"
    data_to = con.execute("SELECT max(report_utc) FROM received WHERE received_utc <= ?", [as_of]).fetchall()[0][0]
    con.execute("INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [utc_now(), as_of, status, files, reports, data_to, code_version(), message])
    con.close()
    if status == "ok":
        log.info("%s ok: %d files, %d new reports, data to %s", as_of, files, reports, data_to)
        return 0
    log.error("%s %s: %s", as_of, status, message)
    return 1


if __name__ == "__main__":
    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(filename="logs/pipeline.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    as_of = datetime.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else utc_now()
    sys.exit(run(as_of))
