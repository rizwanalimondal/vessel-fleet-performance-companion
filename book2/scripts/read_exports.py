from pathlib import Path

import numpy as np
import pandas as pd

from parsers import COLUMNS, read_agent, read_office, read_portal

folder = "data/raw/raw_exports/"
raw = pd.concat([read_portal(folder + "cormorant_vessel_portal.csv"),
                 read_agent(folder + "fulmar_agent_report.csv"),
                 read_office(folder + "petrel_fleet_office.csv")], ignore_index=True)
print(raw.groupby("vessel").size())

reference = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])[COLUMNS]
key = ["vessel", "report_utc"]
pairs = raw.drop_duplicates(key).merge(reference.drop_duplicates(key), on=key,
                                       suffixes=("", "_ref"), validate="one_to_one")
print(len(pairs), "reports matched")

for column in COLUMNS[2:]:
    mine, theirs = pairs[column], pairs[column + "_ref"]
    if pd.api.types.is_numeric_dtype(mine):
        same = np.isclose(mine, theirs, atol=0.005) | (mine.isna() & theirs.isna())
    else:
        same = (mine == theirs) | (mine.isna() & theirs.isna())
    if not same.all():
        print(column, (~same).sum(), "differences")
print("comparison finished")

Path("data/clean").mkdir(exist_ok=True)
raw.to_csv("data/clean/noon_reports_exports.csv", index=False)
