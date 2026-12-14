"""Exercise 13.4: the reader by heading against the reader by position, on both templates."""
import pandas as pd
import pytest

import workbooks
import workbooks_by_heading

ORIGINAL = "data/raw/fleet/raw/excel/tern_2026.xlsx"
CHANGED = "data/raw/tern_2026_new_template.xlsx"


def test_original_template_reads_as_by_position():
    by_heading = workbooks_by_heading.read_workbook(ORIGINAL)
    by_position = workbooks.read_workbook(ORIGINAL)
    pd.testing.assert_frame_equal(by_heading, by_position, check_dtype=False)


def test_changed_template_reads_the_same_reports():
    original = workbooks_by_heading.read_workbook(ORIGINAL)
    changed = workbooks_by_heading.read_workbook(CHANGED)
    pd.testing.assert_frame_equal(changed, original, check_dtype=False)


def test_missing_heading_is_refused():
    sheet = pd.read_excel(ORIGINAL, sheet_name="Jan 2026", header=None)
    sheet.iloc[5, 20] = "Main engine"          # the heading 'ME' renamed
    with pytest.raises(ValueError, match="heading 'ME' found 0 times"):
        workbooks_by_heading.find_columns(sheet, "Jan 2026")
