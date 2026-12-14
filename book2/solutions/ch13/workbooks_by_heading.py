"""Exercise 13.4: the monthly workbooks read by heading, so that a moved column is still found."""
from datetime import datetime
from pathlib import Path

import pandas as pd

HEADINGS = {"report_type": "Report", "voyage_id": "Voyage", "steaming_hours": "Hours",
            "distance_og_nm": "Over ground", "me_foc_mt": "ME", "me_fuel": "Fuel",
            "rob_mt": "ROB t", "condition": "Cond."}
TIME = {"date": "Date (SMT)", "time": "Time", "zone": "Zone"}


def find_columns(sheet, name):
    """Position of every heading needed, from the combined heading row of check_headings.
    Stops if a heading is missing or appears more than once."""
    headings = sheet.iloc[5].fillna(sheet.iloc[4])
    positions = {}
    for column, heading in {**TIME, **HEADINGS}.items():
        found = [position for position, cell in enumerate(headings) if cell == heading]
        if len(found) != 1:
            raise ValueError(f"{name}: heading {heading!r} found {len(found)} times, expected once")
        positions[column] = found[0]
    return positions


def read_workbook(path):
    """Every report in one workbook, with the columns named in HEADINGS and the time in UTC."""
    frames = []
    for name, sheet in pd.read_excel(path, sheet_name=None, header=None).items():
        positions = find_columns(sheet, f"{Path(path).name} {name}")
        body = sheet.iloc[6:]
        body = body[body[positions["date"]].map(lambda cell: isinstance(cell, datetime))]
        frames.append(pd.DataFrame({column: body[position].to_numpy()
                                    for column, position in positions.items()}))
    book = pd.concat(frames, ignore_index=True)
    local = pd.to_datetime(book["date"]) + pd.to_timedelta(book["time"].astype(str) + ":00")
    table = book[list(HEADINGS)].copy()
    table.insert(0, "report_utc", local - pd.to_timedelta(book["zone"].astype(int), unit="h"))
    return table
