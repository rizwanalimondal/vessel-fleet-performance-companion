"""Checks of the companion dataset. Run with:  python -m pytest tests

1. The files of version 1 are unchanged, so every value quoted in Book 1 still reproduces.
2. Every raw file of the fleet extension, read with the reference readers, gives exactly the
   harmonised file data/fleet/noon_reports_fleet.csv.
3. The answer keys agree with the data they describe.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from parse_raw import COLUMNS, read_fixed_width, read_fleet  # noqa: E402

FLEET = ROOT / "data" / "fleet"
TRUTH = ROOT / "truth" / "fleet"


def test_version_1_files_unchanged():
    for line in (ROOT / "tests" / "v1.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name


def _same(a, b):
    if a.dtype.kind in "fiu" or b.dtype.kind in "fiu":
        return np.isclose(pd.to_numeric(a).astype(float), pd.to_numeric(b).astype(float), equal_nan=True, atol=1e-9)
    return ((a.astype(str) == b.astype(str)) | (a.isna() & b.isna())).to_numpy()


def test_raw_formats_give_the_harmonised_file():
    parsed = read_fleet(FLEET)
    harm = pd.read_csv(FLEET / "noon_reports_fleet.csv")
    for d in (parsed, harm):
        for c in ("received_utc", "report_utc", "report_smt"):
            d[c] = pd.to_datetime(d[c])
        d["remarks"] = d["remarks"].fillna("")
    key = ["vessel", "report_id", "revision", "received_utc", "report_utc"]
    parsed = parsed.sort_values(key).reset_index(drop=True)
    harm = harm.sort_values(key).reset_index(drop=True)
    assert len(parsed) == len(harm)
    for c in COLUMNS:
        assert _same(parsed[c], harm[c]).all(), c


def test_legacy_file_of_the_capstone_ship_is_readable():
    r = read_fixed_width(FLEET / "raw" / "razorbill_legacy_abstract.txt")
    assert len(r) > 300 and r.report_utc.min() >= pd.Timestamp("2025-07-01")


def test_answer_keys_refer_to_real_reports():
    clean = pd.read_csv(TRUTH / "noon_reports_fleet_clean.csv")
    errors = pd.read_csv(TRUTH / "injected_errors.csv")
    res = pd.read_csv(TRUTH / "resubmissions.csv")
    assert set(errors.report_id) <= set(clean.report_id)
    assert set(res.report_id) <= set(clean.report_id)
    truth = pd.read_csv(TRUTH / "truth_reports.csv")
    assert list(truth.report_id) == list(clean.report_id)
