import mailbox
import re
from pathlib import Path

import pandas as pd

FIELD = re.compile(r"^([A-Z /]+?):\s*(.*)$")


def fields(message):
    """Every 'NAME: value' line in the body of an e-mailed report, as a dictionary."""
    body = message.get_payload(decode=True).decode("utf-8")
    found = {}
    for line in body.splitlines():
        match = FIELD.match(line.strip())
        if match:
            found[match.group(1)] = match.group(2)
    return found


def value(text):
    """A number from a report field, or None where the ship wrote NIL."""
    return None if text == "NIL" else float(text)


def report(message):
    """The main fields of one e-mailed report."""
    f = fields(message)
    local, zone = re.match(r"(\S+ \d{4})\s+ZONE: ([+-]\d+)", f["DATE SMT"]).groups()
    local = pd.to_datetime(local, format="%d/%m/%Y %H%M")
    distance = re.match(r"(\S+) NM", f["DIST OG"]).group(1)
    grade, consumed = f["ME CONS"].split()[:2]
    return {"report_id": f["REPORT ID"],
            "revision": 2 if "CORRECTED" in f["RPT TYPE"] else 1,
            "received_utc": pd.Timestamp(message["Date"]).tz_convert("UTC").tz_localize(None),
            "vessel": f["VSL"].split(" ", 1)[1].title(),
            "report_type": f["RPT TYPE"].split()[0],
            "report_utc": local - pd.Timedelta(hours=int(zone)),
            "steaming_hours": value(f["STEAMING TIME"].split()[0]),
            "distance_og_nm": value(distance),
            "me_fuel": grade, "me_foc_mt": value(consumed),
            "rob_mt": value(f["ROB"].split()[0])}


rows = []
for path in sorted(Path("data/raw/fleet/raw/email").glob("*.mbox")):
    box = mailbox.mbox(path)
    rows += [report(message) for message in box]
    box.close()
mail = pd.DataFrame(rows)
print(mail.groupby("vessel").size())
print(mail.iloc[0])


harmonised = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                         parse_dates=["report_utc", "received_utc"])
key = ["report_id", "revision", "received_utc"]
pairs = mail.merge(harmonised, on=key, suffixes=("", "_ref"), validate="one_to_one")
print(len(pairs))
for column in ["report_type", "report_utc", "steaming_hours", "distance_og_nm",
               "me_fuel", "me_foc_mt", "rob_mt"]:
    same = (pairs[column] == pairs[column + "_ref"]) | (pairs[column].isna() & pairs[column + "_ref"].isna())
    print(column, (~same).sum())
