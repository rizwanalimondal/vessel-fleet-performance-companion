"""Reference readers for the raw report formats of the fleet extension.

Each reader returns the common layout of data/fleet/noon_reports_fleet.csv. The test
tests/test_v2.py reads every raw file with them and compares the result with that file,
so the raw formats and the harmonised file are known to hold the same reports.
Book 2, Chapter 5, develops readers of this kind step by step.
"""
import json
import mailbox
import re
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = ["report_id", "revision", "received_utc", "vessel", "report_type", "report_utc", "report_smt", "utc_offset_h",
           "voyage_id", "from_port", "to_port", "eu_scope_pct", "condition", "lat", "lon", "course_deg",
           "draft_fwd_m", "draft_aft_m", "cargo_mt", "steaming_hours", "distance_og_nm", "distance_tw_nm",
           "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt", "ae_foc_mt", "blr_foc_mt", "me_fuel",
           "ae_fuel", "lcv_mj_kg", "wind_bf_rep", "wind_kn_rep", "wind_rel_dir_deg", "wave_m_rep", "sea_temp_c",
           "water_depth_m", "rob_mt", "remarks"]
TYPES = {"N": "NOON", "D": "DEPARTURE", "A": "ARRIVAL", "P": "PORT"}


def eu_scope(df, ports):
    eu = dict(zip(ports.port, ports.eu_eea))
    a, b = df.from_port.map(eu).fillna(False).astype(bool), df.to_port.map(eu).fillna(False).astype(bool)
    voyage = np.where(a & b, 100, np.where(a | b, 50, 0))
    return np.where(df.report_type == "PORT", np.where(b, 100, 0), voyage)


def finish(df, ports):
    df["report_smt"] = df.report_utc + pd.to_timedelta(df.utc_offset_h, unit="h")
    df["eu_scope_pct"] = eu_scope(df, ports)
    df["remarks"] = ["" if pd.isna(x) else str(x) for x in df.remarks]
    return df[COLUMNS]


def dm_to_deg(text):
    """'45-32.1N' or '041-23.8W' to signed decimal degrees."""
    m = re.fullmatch(r"(\d+)-(\d+\.\d)([NSEW])", text.strip())
    deg = int(m.group(1)) + float(m.group(2)) / 60
    return -deg if m.group(3) in "SW" else deg


def read_portal(path, ports):
    p = pd.read_csv(path)
    df = pd.DataFrame({
        "report_id": p["Rpt ID"], "revision": p["Rev"], "received_utc": pd.to_datetime(p["Received (UTC)"], format="%d-%b-%Y %H:%M"),
        "vessel": p["Vessel"].str.title(), "report_type": p["Rpt"].map(TYPES),
        "report_utc": pd.to_datetime(p["Report Date (UTC)"], format="%d-%b-%Y %H:%M"), "utc_offset_h": p["Zone"],
        "voyage_id": p["Voy"], "from_port": p["From"], "to_port": p["To"], "condition": p["Cond"].map({"L": "LADEN", "B": "BALLAST"}),
        "lat": p["Lat"], "lon": p["Lon"], "course_deg": p["Course"].astype("Int64"), "draft_fwd_m": p["Fwd"], "draft_aft_m": p["Aft"],
        "cargo_mt": p["Cargo t"], "steaming_hours": p["Hrs"], "distance_og_nm": p["Dist OG"], "distance_tw_nm": p["Dist TW"],
        "speed_og_kn": p["Spd OG"], "speed_tw_kn": p["Spd TW"], "rpm": p["RPM"], "shaft_power_kw": p["SHP kW"],
        "me_foc_mt": p["ME VLSFO"].where(p["ME VLSFO"] > 0, p["ME MGO"]),
        "me_fuel": np.where(p["ME MGO"] > 0, "MGO", "VLSFO"), "ae_foc_mt": p["AE t"], "blr_foc_mt": p["Blr t"], "lcv_mj_kg": p["LCV"],
        "wind_bf_rep": p["BF"], "wind_kn_rep": p["Wind kn"], "wind_rel_dir_deg": p["Rel dir"], "wave_m_rep": p["Wave m"],
        "sea_temp_c": p["SST"], "water_depth_m": p["Depth"], "rob_mt": p["ROB"], "remarks": p["Remarks"]})
    # a missing consumption appears as an empty cell in one grade and zero in the other
    both_missing = p["ME VLSFO"].isna() | p["ME MGO"].isna()
    df.loc[both_missing, "me_foc_mt"] = np.nan
    df.loc[both_missing, "me_fuel"] = np.where(p.loc[both_missing, "ME MGO"].isna(), "MGO", "VLSFO")
    df["me_fuel"] = np.where((df.me_foc_mt == 0) & (df.lcv_mj_kg == 42.7), "MGO", df.me_fuel)
    df["ae_fuel"] = df.me_fuel
    return finish(df, ports)


def strip_unit(s):
    return pd.to_numeric(s.str.replace(r"[^0-9.\-]", "", regex=True).replace({"-": None, "": None}), errors="coerce")


def read_agent(path, ports, vessel):
    a = pd.read_csv(path, skiprows=2, dtype=str, keep_default_na=False)
    smt = a["Ship time"].str.extract(r"(\d{4}) \(([+-]\d+)\)")
    pos = a["Position"].str.split(" ", expand=True)
    me = a["ME fuel"].str.split(" ", n=1, expand=True)
    df = pd.DataFrame({
        "report_id": a["Report no"], "revision": a["Version"].map({"ORIGINAL": 1, "CORRECTED": 2}),
        "received_utc": pd.to_datetime(a["Received"], format="%Y%m%d %H%M"), "vessel": vessel,
        "report_type": a["Report"].map({"NOON REPORT": "NOON", "DEPARTURE NOTICE": "DEPARTURE", "ARRIVAL NOTICE": "ARRIVAL", "IN PORT": "PORT"}),
        "report_utc": pd.to_datetime(a["Date"] + a["Time UTC"], format="%Y%m%d%H%M"), "utc_offset_h": smt[1].astype(int),
        "voyage_id": a["Voyage"], "from_port": a["From"], "to_port": a["To"], "condition": a["Status"].str.upper(),
        "lat": pos[0].map(dm_to_deg).round(3), "lon": pos[1].map(dm_to_deg).round(3), "course_deg": strip_unit(a["Course"]).astype("Int64"),
        "draft_fwd_m": a["Draft F/A"].str.split("/").str[0].astype(float), "draft_aft_m": a["Draft F/A"].str.split("/").str[1].astype(float),
        "cargo_mt": strip_unit(a["Cargo"]), "steaming_hours": strip_unit(a["Steaming"]), "distance_og_nm": strip_unit(a["Distance"]),
        "distance_tw_nm": strip_unit(a["Log dist"]), "speed_og_kn": strip_unit(a["SOG"]), "speed_tw_kn": strip_unit(a["STW"]),
        "rpm": strip_unit(a["Revs"]), "shaft_power_kw": strip_unit(a["Shaft power"]), "me_fuel": me[0], "me_foc_mt": strip_unit(me[1]),
        "ae_foc_mt": strip_unit(a["AE fuel"]), "blr_foc_mt": strip_unit(a["Boiler"]), "lcv_mj_kg": strip_unit(a["LCV MJ/kg"]),
        "wind_bf_rep": strip_unit(a["Wind"]).astype(int), "wind_kn_rep": strip_unit(a["Wind kn"]), "wind_rel_dir_deg": strip_unit(a["Wind rel"]).astype(int),
        "wave_m_rep": strip_unit(a["Sea m"]), "sea_temp_c": strip_unit(a["SST"]), "water_depth_m": strip_unit(a["Depth"]),
        "rob_mt": strip_unit(a["ROB"]), "remarks": a["Comments"]})
    df["ae_fuel"] = df.me_fuel
    return finish(df, ports)


FIELD = re.compile(r"^([A-Z /]+?):\s*(.*)$")


def read_email(paths, ports):
    recs = []
    for path in paths:
        for msg in mailbox.mbox(str(path)):
            body = msg.get_payload(decode=True).decode("utf-8")
            f = {}
            for line in body.splitlines():
                m = FIELD.match(line.strip())
                if m:
                    f[m.group(1)] = m.group(2)
            num = lambda s: None if s in ("NIL", "") else float(s)
            voy = re.match(r"(\S+)\s+FROM: (.+?)\s+TO: (.+)", f["VOY NO"])
            smt = re.match(r"(\S+ \d{4})\s+ZONE: ([+-]\d+)", f["DATE SMT"])
            lat, lon = f["POSN"].split()
            dog, dtw = re.match(r"(\S+) NM\s+DIST LOG: (\S+)", f["DIST OG"]).groups()
            sog, stw = re.match(r"(\S+) KTS\s+AVG SPD LOG: (\S+)", f["AVG SPD OG"]).groups()
            cond, cargo = re.match(r"(\S+)\s+CARGO: (\S+) MT", f["CONDITION"]).groups()
            fwd, aft = re.match(r"(\S+) / (\S+) M", f["DRAFT F/A"]).groups()
            mef, mec = f["ME CONS"].replace(" MT", "").split()
            aef, aec = f["AE CONS"].replace(" MT", "").split()
            bf, wkn, wrel = re.match(r"BF (\d+) \((\S+) KTS\) REL (\d+) DEG", f["WIND"]).groups()
            sst, depth = re.match(r"(\S+) C\s+DEPTH: (\S+) M", f["SEA TEMP"]).groups()
            zone = int(smt.group(2))
            local = pd.to_datetime(smt.group(1), format="%d/%m/%Y %H%M")
            recs.append(dict(
                report_id=f["REPORT ID"], revision=2 if "CORRECTED" in f["RPT TYPE"] else 1,
                received_utc=pd.Timestamp(msg["Date"]).tz_convert("UTC").tz_localize(None),
                vessel=f["VSL"].split(" ", 1)[1].title(), report_type=f["RPT TYPE"].split()[0], report_utc=local - pd.Timedelta(hours=zone),
                utc_offset_h=zone, voyage_id=voy.group(1), from_port=voy.group(2).title(), to_port=voy.group(3).title(),
                condition=cond, lat=round(dm_to_deg(lat), 3), lon=round(dm_to_deg(lon), 3),
                course_deg=None if f["COURSE"] == "---" else int(f["COURSE"]), draft_fwd_m=float(fwd), draft_aft_m=float(aft),
                cargo_mt=float(cargo), steaming_hours=num(f["STEAMING TIME"].replace(" HRS", "")), distance_og_nm=num(dog),
                distance_tw_nm=num(dtw), speed_og_kn=num(sog), speed_tw_kn=num(stw), rpm=num(f["AVG RPM"]), shaft_power_kw=None,
                me_foc_mt=num(mec), ae_foc_mt=num(aec), blr_foc_mt=num(f["BLR CONS"].replace(" MT", "")), me_fuel=mef, ae_fuel=aef,
                lcv_mj_kg=num(f["LCV"].replace(" MJ/KG", "")), wind_bf_rep=int(bf), wind_kn_rep=num(wkn), wind_rel_dir_deg=int(wrel),
                wave_m_rep=num(f["SEA"].replace(" M", "")), sea_temp_c=num(sst), water_depth_m=num(depth),
                rob_mt=num(f["ROB"].replace(" MT", "")), remarks="" if f["REMARKS"] == "NIL" else f["REMARKS"].capitalize()))
    df = pd.DataFrame(recs)
    df["course_deg"] = df.course_deg.astype("Int64")
    df["shaft_power_kw"] = np.nan
    return finish(df, ports)


def read_excel_monthly(paths, ports, vessel):
    frames = []
    for path in paths:
        for sheet, x in pd.read_excel(path, sheet_name=None, header=None, skiprows=6).items():
            x = x[pd.to_datetime(x[0], errors="coerce").notna()]      # drop the TOTAL row and the signature
            frames.append(x)
    x = pd.concat(frames, ignore_index=True)
    local = pd.to_datetime(x[0].astype(str).str[:10] + " " + x[1].astype(str))
    df = pd.DataFrame({
        "report_id": None, "revision": 1, "received_utc": pd.NaT, "vessel": vessel, "report_type": x[3],
        "report_utc": local - pd.to_timedelta(x[2].astype(int), unit="h"), "utc_offset_h": x[2].astype(int), "voyage_id": x[4],
        "from_port": x[5], "to_port": x[6], "cargo_mt": x[7].astype(float), "lat": x[8], "lon": x[9], "course_deg": x[10].astype("Int64"),
        "draft_fwd_m": x[11], "draft_aft_m": x[12], "steaming_hours": x[13], "distance_og_nm": x[14], "distance_tw_nm": x[15],
        "speed_og_kn": x[16], "speed_tw_kn": x[17], "rpm": x[18], "shaft_power_kw": x[19], "me_foc_mt": x[20], "ae_foc_mt": x[21],
        "blr_foc_mt": x[22], "me_fuel": x[23], "ae_fuel": x[23], "lcv_mj_kg": x[24], "wind_bf_rep": x[25].astype(int),
        "wind_kn_rep": x[26], "wind_rel_dir_deg": x[27].astype(int), "wave_m_rep": x[28], "sea_temp_c": x[29],
        "water_depth_m": x[30], "rob_mt": x[31], "condition": x[32], "remarks": x[33]})
    df = df.sort_values("report_utc").reset_index(drop=True)
    df["report_id"] = [f"{vessel[:3].upper()}{i:05d}" for i in range(1, len(df) + 1)]
    return finish(df, ports)


def read_json_api(path, ports):
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    vessel = doc["vessel"]["name"].split(" ", 1)[1].title()
    df = pd.json_normalize(doc["reports"])
    cons = {c: [] for c in ("ME", "AE", "BOILER")}
    fuel = []
    for items in df["consumption"]:
        d = {i["consumer"]: i for i in items}
        for c in cons:
            cons[c].append(d[c]["mt"])
        fuel.append(d["ME"]["fuel"])
    out = pd.DataFrame({
        "report_id": df["id"], "revision": df["revision"], "received_utc": pd.to_datetime(df["received"]).dt.tz_localize(None),
        "vessel": vessel, "report_type": df["type"], "report_utc": pd.to_datetime(df["time.utc"]).dt.tz_localize(None),
        "utc_offset_h": df["time.utc_offset_h"], "voyage_id": df["voyage.id"], "from_port": df["voyage.from_port"],
        "to_port": df["voyage.to_port"], "condition": df["voyage.condition"], "cargo_mt": df["voyage.cargo_mt"],
        "lat": df["position.lat"], "lon": df["position.lon"], "course_deg": df["position.course_deg"].astype("Int64"),
        "draft_fwd_m": df["draught.fwd_m"], "draft_aft_m": df["draught.aft_m"], "steaming_hours": df["navigation.steaming_h"],
        "distance_og_nm": df["navigation.distance_og_nm"], "distance_tw_nm": df["navigation.distance_log_nm"],
        "speed_og_kn": df["navigation.sog_kn"], "speed_tw_kn": df["navigation.log_speed_kn"], "rpm": df["engine.rpm"],
        "shaft_power_kw": df["engine.shaft_power_kw"], "me_foc_mt": cons["ME"], "ae_foc_mt": cons["AE"], "blr_foc_mt": cons["BOILER"],
        "me_fuel": fuel, "ae_fuel": fuel, "lcv_mj_kg": df["fuel.lcv_mj_kg"], "rob_mt": df["fuel.rob_mt"],
        "wind_bf_rep": df["weather.beaufort"], "wind_kn_rep": df["weather.wind_kn"], "wind_rel_dir_deg": df["weather.wind_rel_deg"],
        "wave_m_rep": df["weather.sea_m"], "sea_temp_c": df["weather.sea_temp_c"], "water_depth_m": df["weather.depth_m"],
        "remarks": df["remarks"]})
    return finish(out, ports)


WIDTHS = [10, 5, 3, 3, 8, 8, 9, 3, 5, 5, 5, 5, 5, 5, 5, 5, 6, 6, 5, 4, 1, 5, 2, 4, 7, 1]
NAMES = ["date", "time", "zone", "typ", "voyage", "lat", "lon", "crs", "dfwd", "daft", "hrs", "dist", "logd", "sog", "logs",
         "rpm", "shp", "mefo", "aefo", "blr", "f", "lcv", "bf", "wave", "rob", "c"]


def read_fixed_width(path):
    """The legacy abstract of MV Razorbill: columns of fixed width separated by single spaces."""
    lines = Path(path).read_text(encoding="ascii").splitlines()
    data = [ln for ln in lines if re.match(r"\d{2}\.\d{2}\.\d{4} ", ln)]
    specs, pos = [], 0
    for w in WIDTHS:
        specs.append((pos, pos + w))
        pos += w + 1
    rows = [[ln[a:b].strip() for a, b in specs] for ln in data]
    x = pd.DataFrame(rows, columns=NAMES).replace("", None)

    def ddmm(s):
        v = float(s[:-1])
        deg = int(v // 100) + (v % 100) / 60
        return round(-deg if s[-1] in "SW" else deg, 3)
    local = pd.to_datetime(x.date + " " + x.time, format="%d.%m.%Y %H%M")
    num = lambda c: pd.to_numeric(x[c])
    return pd.DataFrame({
        "vessel": "Razorbill", "report_type": x.typ.map({"NON": "NOON", "DEP": "DEPARTURE", "ARR": "ARRIVAL", "PRT": "PORT"}),
        "report_utc": local - pd.to_timedelta(x.zone.astype(int), unit="h"), "report_smt": local, "utc_offset_h": x.zone.astype(int),
        "voyage_id": x.voyage, "condition": x.c.map({"L": "LADEN", "B": "BALLAST"}), "lat": x.lat.map(ddmm), "lon": x.lon.map(ddmm),
        "course_deg": num("crs").astype("Int64"), "draft_fwd_m": num("dfwd"), "draft_aft_m": num("daft"), "steaming_hours": num("hrs"),
        "distance_og_nm": num("dist"), "distance_tw_nm": num("logd"), "speed_og_kn": num("sog"), "speed_tw_kn": num("logs"),
        "rpm": num("rpm"), "shaft_power_kw": num("shp"), "me_foc_mt": num("mefo"), "ae_foc_mt": num("aefo"), "blr_foc_mt": num("blr"),
        "me_fuel": x.f.map({"V": "VLSFO", "M": "MGO"}), "lcv_mj_kg": num("lcv"), "wind_bf_rep": num("bf"), "wave_m_rep": num("wave"),
        "rob_mt": num("rob")})


def read_fleet(data_dir):
    """Every raw file of the fleet extension, except MV Razorbill's, in the common layout."""
    raw = Path(data_dir) / "raw"
    ports = pd.read_csv(Path(data_dir) / "ports.csv")
    parts = [read_portal(raw / "shearwater_vessel_portal.csv", ports), read_portal(raw / "guillemot_vessel_portal.csv", ports),
             read_agent(raw / "kittiwake_agent_report.csv", ports, "Kittiwake"),
             read_email(sorted((raw / "email").glob("*.mbox")), ports),
             read_excel_monthly(sorted((raw / "excel").glob("gannet_*.xlsx")), ports, "Gannet"),
             read_excel_monthly(sorted((raw / "excel").glob("tern_*.xlsx")), ports, "Tern"),
             read_json_api(raw / "albatross_platform_export.json", ports)]
    return pd.concat(parts, ignore_index=True)
