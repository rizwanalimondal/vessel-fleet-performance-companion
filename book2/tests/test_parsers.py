from math import isclose, isnan

import pandas as pd

from parsers import read_agent, read_office, read_portal


def test_portal_grades_and_missing_values():
    portal = read_portal("tests/files/portal_sample.csv")
    assert portal["me_fuel"].tolist() == ["VLSFO", "MGO", "MGO"]
    assert isclose(portal.loc[1, "me_foc_mt"], 24.10) and isnan(portal.loc[1, "speed_tw_kn"])


def test_agent_skips_title_and_footer():
    agent = read_agent("tests/files/agent_sample.csv")
    assert len(agent) == 2 and isclose(agent.loc[0, "draft_aft_m"], 10.95)


def test_office_time_units_and_codes():
    office = read_office("tests/files/office_sample.csv")
    assert office.loc[1, "report_utc"] == pd.Timestamp("2023-03-15 11:00")
    assert isclose(office.loc[0, "me_foc_mt"], 21.36) and office.loc[1, "condition"] == "LADEN"
