"""Exercise 6.6: a corrections table, a function that applies it, and two checks."""
import hashlib
from pathlib import Path

import pandas as pd

from quality import prepare

RAW = Path("data/raw/fleet/noon_reports_fleet.csv")


def apply_corrections(reports, corrections):
    """Return a corrected copy of the reports; the table given is not changed."""
    corrected = reports.copy()
    for _, fix in corrections.iterrows():
        row = corrected["report_id"] == fix["report_id"]
        if row.sum() == 0:
            raise ValueError(f"{fix['report_id']} is not in the reports")
        current = corrected.loc[row, fix["column"]]
        if not (current - fix["reported_value"]).abs().lt(0.005).all():
            raise ValueError(f"{fix['report_id']} {fix['column']} is {current.iloc[0]}, "
                             f"not {fix['reported_value']} as the correction expects")
        corrected.loc[row, fix["column"]] = fix["corrected_value"]
    return corrected


before_hash = hashlib.sha256(RAW.read_bytes()).hexdigest()
reports = pd.read_csv(RAW, parse_dates=["report_utc", "report_smt", "received_utc"])
reports = reports.sort_values(["report_id", "revision", "received_utc"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
reports = reports.drop_duplicates(subset=["vessel", "report_utc"], keep="last")
ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv")
bunkers = pd.read_csv("data/raw/fleet/bunker_log_fleet.csv", parse_dates=["stem_date"])
corrections = pd.read_csv("solutions/ch06/files/corrections.csv")

fixed = apply_corrections(reports, corrections)
for name, table in [("as reported", reports), ("corrected", fixed)]:
    row = prepare(table, ships, bunkers).set_index("report_id").loc["PUF00404"]
    print(f"{name}: me_foc_mt {row['me_foc_mt']}, gap {row['gap_mt']:.2f} t")
print("raw file unchanged:", hashlib.sha256(RAW.read_bytes()).hexdigest() == before_hash)
print("reports in memory unchanged:", reports.loc[reports["report_id"] == "PUF00404", "me_foc_mt"].iloc[0])
