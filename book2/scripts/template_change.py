from datetime import datetime

import pandas as pd

POSITIONS = {"report_type": 3, "steaming_hours": 13, "me_foc_mt": 20, "me_fuel": 23}

frames = []
for name, sheet in pd.read_excel("data/raw/tern_2026_new_template.xlsx", sheet_name=None,
                                 header=None, skiprows=6).items():
    reports = sheet[sheet[0].map(lambda cell: isinstance(cell, datetime))]
    frames.append(pd.DataFrame({column: reports[position] for column, position in POSITIONS.items()})
                  .assign(month=name))
tern = pd.concat(frames, ignore_index=True)

sea = tern[tern["report_type"] == "NOON"]
print(sea.groupby("month", sort=False)["me_foc_mt"].agg(["count", "mean"]).round(2))
print(sea["me_fuel"].unique())
