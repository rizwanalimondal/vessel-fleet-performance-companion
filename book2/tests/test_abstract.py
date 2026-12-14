from math import isclose, isnan

import pandas as pd

from abstract import read_abstract

SAMPLE = "tests/files/abstract_sample.txt"


def test_headings_skipped_and_corrected_line_kept():
    table = read_abstract(SAMPLE, "Razorbill")
    assert len(table) == 8 and table["report_utc"].is_unique
    assert table.loc[table["report_smt"] == "2025-07-30 12:00", "draft_fwd_m"].item() == 5.77


def test_time_position_and_codes():
    first = read_abstract(SAMPLE, "Razorbill").iloc[0]
    assert first["report_utc"] == pd.Timestamp("2025-07-01 16:00")
    assert isclose(first["lat"], 21 + 48.1 / 60) and isclose(first["lon"], -(50 + 9.3 / 60))
    assert (first["report_type"], first["condition"], first["me_fuel"]) == ("NOON", "BALLAST", "VLSFO")


def test_blank_field_is_missing():
    port = read_abstract(SAMPLE, "Razorbill").query("report_type == 'PORT'").iloc[0]
    assert isnan(port["course_deg"])
