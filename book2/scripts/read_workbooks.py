from datetime import datetime
from pathlib import Path

import pandas as pd

first = pd.read_excel("data/raw/fleet/raw/excel/tern_2024.xlsx", sheet_name="Jan 2024", header=4)
print(first.columns[:13].tolist())

POSITIONS = {"report_type": 3, "voyage_id": 4, "steaming_hours": 13, "distance_og_nm": 14,
             "me_foc_mt": 20, "me_fuel": 23, "rob_mt": 31, "condition": 32}

frames = []
for path in sorted(Path("data/raw/fleet/raw/excel").glob("tern_*.xlsx")):
    sheets = pd.read_excel(path, sheet_name=None, header=None, skiprows=6)
    for name, sheet in sheets.items():
        is_report = sheet[0].map(lambda cell: isinstance(cell, datetime))
        frames.append(sheet[is_report])
book = pd.concat(frames, ignore_index=True)

tern = pd.DataFrame({name: book[position] for name, position in POSITIONS.items()})
local = pd.to_datetime(book[0]) + pd.to_timedelta(book[1].astype(str) + ":00")
tern.insert(0, "report_utc", local - pd.to_timedelta(book[2].astype(int), unit="h"))
print(len(frames), len(tern))
print(tern[["report_utc", "report_type", "me_foc_mt", "rob_mt"]].head(3))

harmonised = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reference = harmonised[harmonised["vessel"] == "Tern"]
pairs = tern.drop_duplicates("report_utc").merge(reference.drop_duplicates("report_utc"), on="report_utc",
                                                 suffixes=("", "_ref"), validate="one_to_one")
print(len(reference), len(pairs))
for column in POSITIONS:
    same = (pairs[column] == pairs[column + "_ref"]) | (pairs[column].isna() & pairs[column + "_ref"].isna())
    print(column, (~same).sum())
