import pytest

from workbooks import read_workbook


def test_current_template_is_read():
    tern = read_workbook("data/raw/fleet/raw/excel/tern_2026.xlsx")
    sea = tern[tern["report_type"] == "NOON"]
    assert len(tern) == 212 and 15 < sea["me_foc_mt"].median() < 35


def test_changed_template_is_refused():
    with pytest.raises(ValueError, match="Apr 2026: column 20"):
        read_workbook("data/raw/tern_2026_new_template.xlsx")
