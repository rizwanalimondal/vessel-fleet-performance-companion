import shutil
from datetime import datetime

import duckdb
import pytest

import pipeline

FEED = "data/raw/portal_daily"
AS_OF = datetime(2026, 4, 4, 6)


@pytest.fixture
def folders(tmp_path, monkeypatch):
    """An empty incoming folder and database of the test's own, holding the files of 1 to 3 April."""
    incoming = tmp_path / "incoming"
    incoming.mkdir()
    for day in ["01", "02", "03"]:
        shutil.copy(f"{FEED}/fleet_2026-04-{day}.csv", incoming)
    monkeypatch.setattr(pipeline, "INCOMING", incoming)
    monkeypatch.setattr(pipeline, "DATABASE", str(tmp_path / "test.duckdb"))
    monkeypatch.setattr(pipeline, "SUMMARY", tmp_path / "summary.csv")
    return incoming


def rows(path):
    with open(path) as file:
        return len(file.readlines()) - 1


def stored():
    with duckdb.connect(pipeline.DATABASE, read_only=True) as con:
        return con.execute("SELECT count(*) FROM received").fetchall()[0][0]


def test_a_second_run_changes_nothing(folders):
    assert pipeline.run(AS_OF) == 0
    first = stored()
    assert pipeline.run(AS_OF) == 0 and stored() == first


def test_a_report_sent_twice_is_stored_once(folders):
    pipeline.run(AS_OF)
    first = stored()
    shutil.copy(folders / "fleet_2026-04-03.csv", folders / "fleet_2026-04-03b.csv")
    assert pipeline.run(AS_OF) == 0 and stored() == first


def test_a_changed_file_stops_the_run(folders):
    pipeline.run(AS_OF)
    with open(folders / "fleet_2026-04-02.csv", "a") as file:
        file.write("\n")
    assert pipeline.run(AS_OF) == 1
    with duckdb.connect(pipeline.DATABASE, read_only=True) as con:
        message = con.execute("SELECT message FROM runs ORDER BY run_utc DESC LIMIT 1").fetchall()[0][0]
    assert "fleet_2026-04-02.csv has changed" in message


def test_a_file_without_a_column_loads_nothing(folders):
    (folders / "fleet_2026-04-03.csv").write_text("report_id,vessel\nX1,Test\n")
    assert pipeline.run(AS_OF) == 1
    assert stored() == rows(folders / "fleet_2026-04-01.csv") + rows(folders / "fleet_2026-04-02.csv")
