"""Exercise 14.4: pipeline.run with a further check, that some file was loaded in the last 36 hours."""
from datetime import timedelta

import duckdb

import pipeline

MAX_SILENCE_H = 36


def last_load(con, as_of):
    """The as-of time of the latest earlier run that loaded a file, or None."""
    return con.execute("SELECT max(as_of) FROM runs WHERE files > 0 AND as_of <= ?", [as_of]).fetchall()[0][0]


def run(as_of):
    code = pipeline.run(as_of)
    con = duckdb.connect(pipeline.DATABASE)
    loaded = last_load(con, as_of)
    if loaded is None or as_of - loaded > timedelta(hours=MAX_SILENCE_H):
        since = "ever" if loaded is None else f"since {loaded:%Y-%m-%d %H:%M}"
        message = f"no file loaded {since}"
        con.execute("""UPDATE runs SET status = 'failed',
                              message = CASE WHEN message = '' THEN ? ELSE message || '; ' || ? END
                       WHERE as_of = ? AND run_utc = (SELECT max(run_utc) FROM runs WHERE as_of = ?)""",
                    [message, message, as_of, as_of])
        pipeline.log.error("%s failed: %s", as_of, message)
        code = 1
    con.close()
    return code
