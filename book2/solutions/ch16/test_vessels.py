"""Exercise 16.3: every ship named in a report table is one of the ships in ships.csv."""
import os
from pathlib import Path

import pandas as pd
import pytest

REPORT = Path(os.environ.get("REPORT_DIR", "results/report"))
TABLES = [path.name for path in sorted(REPORT.glob("*.csv")) if path.name != "ships.csv"]


@pytest.mark.parametrize("table", TABLES)
def test_every_vessel_is_a_known_ship(table):
    known = set(pd.read_csv(REPORT / "ships.csv")["vessel"])
    frame = pd.read_csv(REPORT / table)
    if "vessel" not in frame.columns:
        pytest.skip(f"{table} has no vessel column")
    unknown = sorted(set(frame["vessel"].dropna()) - known)
    assert not unknown, f"{table}: unknown ships {unknown}"
