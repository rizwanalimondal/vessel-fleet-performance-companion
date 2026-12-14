"""Exercise 5.4: every column of the version 2 layout from the e-mailed reports, compared with the harmonised file."""
import mailbox
import re
from pathlib import Path

import numpy as np
import pandas as pd

FIELD = re.compile(r"^([A-Z /]+?):\s*(.*)$")
EU = pd.read_csv("data/raw/fleet/ports.csv").set_index("port")["eu_eea"]


def fields(message):
    """Every 'NAME: value' in the body, as a dictionary; a line may hold several, two spaces apart."""
    body = message.get_payload(decode=True).decode("utf-8")
    found = {}
    for line in body.splitlines():
        for part in re.split(r"\s{2,}", line.strip()):
            match = FIELD.match(part)
            if match:
                found[match.group(1)] = match.group(2)
    return found


def value(text):
    """A number from the start of a field, or NaN where the ship wrote NIL or ---."""
    text = text.split()[0] if text.strip() else "NIL"
    return np.nan if text in ("NIL", "---") else float(text)


def degrees(text):
    """'43-21.6N' or '003-03.0W' as decimal degrees."""
    whole, minutes = text[:-1].split("-")
    sign = -1 if text[-1] in "SW" else 1
    return sign * (int(whole) + float(minutes) / 60)


def scope(report_type, origin, destination):
    """Share of the fuel within EU scope, by the rule of Chapter 15."""
    ends = int(EU.get(origin, False)) + int(EU.get(destination, False))
    return 100 * (ends // 2) if report_type == "PORT" else 50 * ends


def report(message):
    f = fields(message)
    corrected = "(CORRECTED)" in message.get_payload(decode=True).decode("utf-8")
    smt = pd.to_datetime(f["DATE SMT"], format="%d/%m/%Y %H%M")
    zone = f["ZONE"]
    lat, lon = f["POSN"].split()
    fwd, aft = re.findall(r"[\d.]+", f["DRAFT F/A"])
    me_grade, me_cons = f["ME CONS"].split()[:2]
    ae_grade, ae_cons = f["AE CONS"].split()[:2]
    wind = re.match(r"BF (\d+) \((\d+) KTS\) REL (\d+) DEG", f["WIND"])
    report_type = f["RPT TYPE"].split()[0]
    origin, destination = f["FROM"].title(), f["TO"].title()
    return {"report_id": f["REPORT ID"], "revision": 2 if corrected else 1,
            "received_utc": pd.Timestamp(message["Date"]).tz_convert("UTC").tz_localize(None),
            "vessel": f["VSL"].split(" ", 1)[1].title(), "report_type": report_type,
            "report_utc": smt - pd.Timedelta(hours=int(zone)), "report_smt": smt, "utc_offset_h": int(zone),
            "voyage_id": f["VOY NO"], "from_port": origin, "to_port": destination,
            "eu_scope_pct": scope(report_type, origin, destination), "condition": f["CONDITION"],
            "lat": degrees(lat), "lon": degrees(lon), "course_deg": value(f["COURSE"]),
            "draft_fwd_m": float(fwd), "draft_aft_m": float(aft), "cargo_mt": value(f["CARGO"]),
            "steaming_hours": value(f["STEAMING TIME"]), "distance_og_nm": value(f["DIST OG"]),
            "distance_tw_nm": value(f["DIST LOG"]), "speed_og_kn": value(f["AVG SPD OG"]),
            "speed_tw_kn": value(f["AVG SPD LOG"]), "rpm": value(f["AVG RPM"]), "shaft_power_kw": np.nan,
            "me_foc_mt": value(me_cons), "ae_foc_mt": value(ae_cons), "blr_foc_mt": value(f["BLR CONS"]),
            "me_fuel": me_grade, "ae_fuel": ae_grade, "lcv_mj_kg": value(f["LCV"]),
            "wind_bf_rep": float(wind.group(1)), "wind_kn_rep": float(wind.group(2)),
            "wind_rel_dir_deg": float(wind.group(3)), "wave_m_rep": value(f["SEA"]),
            "sea_temp_c": value(f["SEA TEMP"]), "water_depth_m": value(f["DEPTH"]),
            "rob_mt": value(f["ROB"]), "remarks": None if f["REMARKS"] == "NIL" else f["REMARKS"].capitalize()}


rows = []
for path in sorted(Path("data/raw/fleet/raw/email").glob("*.mbox")):
    box = mailbox.mbox(path)
    rows += [report(message) for message in box]
    box.close()
mail = pd.DataFrame(rows)

harmonised = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                         parse_dates=["report_utc", "report_smt", "received_utc"])
key = ["report_id", "revision", "received_utc"]
pairs = mail.merge(harmonised, on=key, suffixes=("", "_ref"), validate="one_to_one")
print(len(mail), "messages,", len(pairs), "matched")
for column in harmonised.columns.drop(key):
    mine, theirs = pairs[column], pairs[column + "_ref"]
    if pd.api.types.is_numeric_dtype(theirs) and pd.api.types.is_numeric_dtype(mine):
        same = np.isclose(mine, theirs, atol=0.005) | (mine.isna() & theirs.isna())
    else:
        same = (mine == theirs) | (mine.isna() & theirs.isna())
    if not same.all():
        print(f"{column}: {(~same).sum()} differences, e.g. {mine[~same].iloc[0]!r} against {theirs[~same].iloc[0]!r}")
print("comparison finished")
