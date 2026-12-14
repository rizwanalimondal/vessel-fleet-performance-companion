"""Reader for the monthly workbooks compiled on board, with a check of their layout (Chapter 13)."""
from datetime import datetime
from pathlib import Path

import pandas as pd

POSITIONS = {"report_type": 3, "voyage_id": 4, "steaming_hours": 13, "distance_og_nm": 14,
             "me_foc_mt": 20, "me_fuel": 23, "rob_mt": 31, "condition": 32}

# headings expected in the two heading rows at the positions read
EXPECTED = {3: "Report", 13: "Hours", 14: "Over ground", 20: "ME", 23: "Fuel", 31: "ROB t", 32: "Cond."}


def check_headings(sheet, name):
    """Stop with a message if a sheet's headings are not where the reader expects them."""
    headings = sheet.iloc[5].fillna(sheet.iloc[4])
    for position, expected in EXPECTED.items():
        found = headings.iloc[position] if position < len(headings) else None
        if found != expected:
            raise ValueError(f"{name}: column {position} is headed {found!r}, expected {expected!r}")


def read_workbook(path):
    """Every report in one workbook, with the columns named in POSITIONS and the time in UTC."""
    frames = []
    for name, sheet in pd.read_excel(path, sheet_name=None, header=None).items():
        check_headings(sheet, f"{Path(path).name} {name}")
        body = sheet.iloc[6:]
        frames.append(body[body[0].map(lambda cell: isinstance(cell, datetime))])
    book = pd.concat(frames, ignore_index=True)
    table = pd.DataFrame({column: book[position] for column, position in POSITIONS.items()})
    local = pd.to_datetime(book[0]) + pd.to_timedelta(book[1].astype(str) + ":00")
    table.insert(0, "report_utc", local - pd.to_timedelta(book[2].astype(int), unit="h"))
    return table
