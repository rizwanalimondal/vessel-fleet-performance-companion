"""Generate the fleet extension of the companion dataset (version 2).

    python tools/generate_fleet.py                 (the published fleet)
    python tools/generate_fleet.py --out ../x      (write elsewhere, for a rebuild check)

Version 2 adds nine fictitious ships to the three of version 1, in the folders data/fleet/
and truth/fleet/. The files of version 1 are not read or written, and a test confirms that
they are unchanged. Every ship, IMO number, voyage, report, document and event is invented.
"""
import argparse
import json
import math
import mailbox
import sys
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_dataset as g  # noqa: E402
from fleet_design import EVENTS, HIDDEN, PORTS, SHIPS, TRADES  # noqa: E402
from fleetsim import Sim, zone_of  # noqa: E402

SEED = 20260
EOL = "\r\n"
ROOT = Path(__file__).resolve().parent.parent
FLEET_END = pd.Timestamp("2026-06-30 23:59")


# ---------------------------------------------------------------- reports from hours
def aggregate(sim):
    v, rng, name = sim.v, sim.rng, sim.name
    h = pd.DataFrame(sim.hours)
    h["dt"] = h["dt"].fillna(1.0)
    times = h["t"].to_numpy()
    rows, truth = [], []
    prev_t = None
    seq = 0
    for when, rtype, rep_zone in sim.reports:
        if prev_t is None:
            prev_t = when
            continue
        i0 = np.searchsorted(times, np.datetime64(prev_t), "left")
        i1 = np.searchsorted(times, np.datetime64(when), "left")
        seg = h.iloc[i0:i1]
        prev_t = when
        if len(seg) == 0:
            continue
        here = h.iloc[min(i1, len(h) - 1)] if rtype in ("NOON", "DEPARTURE") else seg.iloc[-1]
        last = seg.iloc[-1]
        sea = seg[seg.at_sea]
        steam = float(sea.dt.sum())
        zone = int(rep_zone)
        seq += 1
        ref = here if rtype == "DEPARTURE" else last     # a departure report describes the voyage beginning
        rec = dict(vessel=name, report_type=rtype, report_utc=when.round("min"), utc_offset_h=zone,
                   voyage_id=ref.vid, condition=ref.cond, cargo_mt=round(float(ref.cargo), 0))
        rec["report_smt"] = (when + pd.Timedelta(hours=zone)).round("min")
        if rtype == "NOON":
            lat, lon, course = here.lat, here.lon, here.heading
        else:
            lat, lon, course = last.lat, last.lon, (last.heading if rtype == "ARRIVAL" else np.nan)
        rec.update(lat=round(float(lat), 3), lon=round(float(lon), 3), course_deg=None if pd.isna(course) else int(round(course)) % 360)
        draft_err = rng.normal(0, 0.03)
        rec.update(draft_fwd_m=round(ref.draft + ref.trim / 2 + draft_err + rng.normal(0, 0.03), 2),
                   draft_aft_m=round(ref.draft - ref.trim / 2 + draft_err + rng.normal(0, 0.03), 2))
        me = float(seg.me.sum())
        ae, bl = float(seg.ae.sum()), float(seg.blr.sum())
        fuel = sea.fuel.mode().iloc[0] if len(sea) else last.fuel
        lcv = float(sea.lcv.mean()) if len(sea) else float(last.lcv)
        if steam > 0:
            dist_og = float((sea.sog * sea.dt).sum())
            dist_tw_true = float((sea.stw * sea.dt).sum())
            v_true = dist_tw_true / steam
            p_avg = float((sea.p * sea.dt).sum() / steam)
            sfoc_true = float((sea.sfoc * sea.dt).sum() / steam)
            F_mean, prop = float(sea.F.mean()), float(sea.prop.mean())
            log_bias = v["log_bias"] + float(sea.voy_log.iloc[0])
            if sim.hidden_active("log_fault", when):
                log_bias -= 0.6
            stw_rep = v_true + log_bias + rng.normal(0, 0.10)
            hs = float(np.sqrt((sea.hs ** 2 * sea.dt).sum() / steam))
            slip = 0.14 + 0.45 * (F_mean * prop - 1) + 0.0035 * hs ** 2 + rng.normal(0, 0.004)
            rpm = v_true * (1852 / 60) / (v["pitch"] * (1 - slip))
            power = np.nan
            if v["has_power"]:
                bias = float(sea.torque_bias.iloc[0])
                if sim.hidden_active("torque_zero", when):
                    bias += 0.03
                power = p_avg * (1 + bias + rng.normal(0, 0.010))
            ws_now = float(here.ws) if rtype == "NOON" else float(last.ws)
            rec.update(steaming_hours=round(steam, 2), distance_og_nm=round(dist_og, 1), distance_tw_nm=round(stw_rep * steam, 1),
                       speed_og_kn=round(dist_og / steam, 2), speed_tw_kn=round(stw_rep, 2), rpm=round(rpm, 1),
                       shaft_power_kw=round(power, 0) if v["has_power"] else np.nan)
            w_rep = ws_now * rng.normal(0.96, 0.08)
            rec.update(wind_bf_rep=g.beaufort(w_rep), wind_kn_rep=round(w_rep, 0),
                       wind_rel_dir_deg=int(round(float(here.psi_w if rtype == "NOON" else last.psi_w) / 10) * 10),
                       wave_m_rep=max(0.5, round(float(here.hs if rtype == "NOON" else last.hs) * rng.normal(0.92, 0.1) * 2) / 2),
                       sea_temp_c=round(float(sea.sea_t.iloc[-1]), 1), water_depth_m=round(float(sea.depth.iloc[-1]), 0))
            if sim.hidden_active("log_fault", when) and rng.random() < 0.25:
                rec["speed_tw_kn"], rec["distance_tw_nm"] = np.nan, np.nan
        else:
            v_true = p_avg = sfoc_true = np.nan
            F_mean, prop, log_bias, hs = float(seg.F.mean()), float(seg.prop.mean()), np.nan, np.nan
            rec.update(steaming_hours=0.0, distance_og_nm=0.0, distance_tw_nm=0.0, speed_og_kn=0.0, speed_tw_kn=0.0, rpm=0.0,
                       shaft_power_kw=0.0 if v["has_power"] else np.nan, wind_bf_rep=3, wind_kn_rep=9.0, wind_rel_dir_deg=0,
                       wave_m_rep=0.5, sea_temp_c=round(float(last.sea_t), 1), water_depth_m=15.0)
        me_rep = me * (1 + v["foc_bias"] + rng.normal(0, 0.006))
        rec.update(me_foc_mt=round(me_rep, 2), ae_foc_mt=round(ae * (1 + rng.normal(0, 0.03)), 2), blr_foc_mt=round(bl, 2),
                   me_fuel=fuel, ae_fuel=fuel, lcv_mj_kg=round(lcv, 2), rob_mt=round(float(last.rob), 1))
        remark = ""
        if steam > 0 and hs > 5.0:
            remark = "Speed reduced, heavy weather"
        if rtype == "PORT" and seg.in_dock.any():
            remark = "In dry dock"
        rec["remarks"] = remark
        rows.append(rec)
        truth.append(dict(vessel=name, report_utc=rec["report_utc"], report_type=rtype, F=round(F_mean, 5),
                          propeller_factor=round(prop, 4), speed_loss_true_pct=round(((F_mean * prop) ** (-1 / v["n"]) - 1) * 100, 3),
                          v_true=round(v_true, 3) if steam else np.nan, p_true=round(p_avg, 1) if steam else np.nan,
                          disp=round(float(last.disp), 0), sfoc_true=round(sfoc_true, 2) if steam else np.nan,
                          log_bias=round(log_bias, 3) if steam else np.nan, hs_true=round(hs, 2) if steam else np.nan,
                          me_foc_true=round(me, 3), steaming_hours=round(steam, 2)))
    df = pd.DataFrame(rows)
    tr = pd.DataFrame(truth)
    # ports for each report: the voyage's ports come from the trade
    return df, tr


def voyage_ports(sim):
    legs = TRADES[sim.v["trade"]]
    out = {}
    h = pd.DataFrame(sim.hours)
    for vid, grp in h.groupby("vid"):
        ports = [p for p in grp.port.unique() if p]
        out[vid] = ports
    return out


# ---------------------------------------------------------------- errors and resubmissions
def inject(df, rng, v):
    """Errors of the kinds a quality layer must find, recorded in the answer key."""
    log = []
    noon = df.index[df.report_type == "NOON"].to_numpy()

    def take(frac, pool=None):
        pool = noon if pool is None else pool
        n = max(2, int(len(pool) * frac))
        return rng.choice(pool, n, replace=False)

    def note(i, kind, col):
        log.append(dict(report_id=df.at[i, "report_id"], error_type=kind, column=col, original_value=df.at[i, col]))

    for i in take(0.004):
        note(i, "distance_decimal_slip", "distance_og_nm"); df.at[i, "distance_og_nm"] = round(df.at[i, "distance_og_nm"] * 10, 1)
    for i in take(0.004):
        note(i, "foc_decimal_slip", "me_foc_mt"); df.at[i, "me_foc_mt"] = round(df.at[i, "me_foc_mt"] / 10, 2)
    for i in take(0.003):
        note(i, "sog_stw_swap", "speed_og_kn")
        a, b = df.at[i, "speed_og_kn"], df.at[i, "speed_tw_kn"]
        df.at[i, "speed_og_kn"], df.at[i, "speed_tw_kn"] = b, a
    for i in take(0.004):
        note(i, "condition_mistagged", "condition")
        df.at[i, "condition"] = "BALLAST" if df.at[i, "condition"] == "LADEN" else "LADEN"
    for i in take(0.003):
        note(i, "draft_digits_transposed", "draft_aft_m")
        s = f"{df.at[i, 'draft_aft_m']:.2f}"
        df.at[i, "draft_aft_m"] = float(s[:-2] + s[-1] + s[-2])
    for col, f in [("rpm", 0.006), ("speed_tw_kn", 0.006), ("me_foc_mt", 0.005)]:
        for i in take(f):
            note(i, "missing_value", col); df.at[i, col] = np.nan
    if v["has_power"]:
        for i in take(0.004):
            note(i, "power_zero", "shaft_power_kw"); df.at[i, "shaft_power_kw"] = 0.0
    for i in take(0.003):
        note(i, "rob_typo", "rob_mt"); df.at[i, "rob_mt"] = round(df.at[i, "rob_mt"] + rng.choice([-1, 1]) * 100, 1)
    err = pd.DataFrame(log)
    return df, err


def resubmit(df, rng):
    """A sample of reports is sent twice: a first version with a mistake, and a corrected one."""
    pool = df.index[df.report_type.isin(["NOON", "ARRIVAL", "DEPARTURE"])].to_numpy()
    pick = rng.choice(pool, max(3, int(len(pool) * 0.015)), replace=False)
    firsts, log = [], []
    for i in sorted(pick):
        r = df.loc[i].copy()
        kind = rng.choice(["rob_mt", "distance_og_nm", "me_foc_mt", "draft_fwd_m", "steaming_hours"])
        good = r[kind]
        if kind == "rob_mt":
            bad = round(good - 10 * rng.integers(3, 30), 1)
        elif kind == "distance_og_nm":
            bad = round(good + rng.choice([-1, 1]) * rng.uniform(15, 60), 1)
        elif kind == "me_foc_mt":
            bad = round(good * rng.uniform(1.05, 1.25), 2)
        elif kind == "draft_fwd_m":
            bad = round(good + rng.choice([-1, 1]) * rng.uniform(0.3, 1.5), 2)
        else:
            bad = round(good + rng.choice([-1, 1]), 2)
        r[kind] = bad
        r["revision"] = 1
        received_2 = df.at[i, "received_utc"] + pd.Timedelta(hours=float(rng.uniform(6, 72)))
        df.at[i, "revision"] = 2
        df.at[i, "received_utc"] = received_2.round("min")
        firsts.append(r)
        log.append(dict(report_id=r.report_id, column=kind, first_value=bad, corrected_value=good,
                        first_received_utc=r.received_utc, corrected_received_utc=df.at[i, "received_utc"]))
    out = pd.concat([df, pd.DataFrame(firsts)], ignore_index=True)
    return out.sort_values(["report_utc", "revision"]).reset_index(drop=True), pd.DataFrame(log)


def duplicate(df, rng):
    """Some reports arrive twice, identical, as e-mail systems and portals sometimes deliver them."""
    pool = df.index[df.report_type == "NOON"].to_numpy()
    pick = rng.choice(pool, max(2, int(len(pool) * 0.004)), replace=False)
    d = df.loc[pick].copy()
    d["received_utc"] = d["received_utc"] + pd.Timedelta(minutes=int(rng.integers(1, 30)))
    log = [dict(report_id=r, error_type="duplicate_report", column="*", original_value="") for r in d.report_id]
    out = pd.concat([df, d], ignore_index=True).sort_values(["report_utc", "revision", "received_utc"]).reset_index(drop=True)
    return out, pd.DataFrame(log)


# ---------------------------------------------------------------- column layout of the harmonised file
COLUMNS = ["report_id", "revision", "received_utc", "vessel", "report_type", "report_utc", "report_smt", "utc_offset_h",
           "voyage_id", "from_port", "to_port", "eu_scope_pct", "condition", "lat", "lon", "course_deg",
           "draft_fwd_m", "draft_aft_m", "cargo_mt", "steaming_hours", "distance_og_nm", "distance_tw_nm",
           "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt", "ae_foc_mt", "blr_foc_mt", "me_fuel",
           "ae_fuel", "lcv_mj_kg", "wind_bf_rep", "wind_kn_rep", "wind_rel_dir_deg", "wave_m_rep", "sea_temp_c",
           "water_depth_m", "rob_mt", "remarks"]


def add_ports(df, sim):
    frm_to = sim.voyages
    df["from_port"] = df.voyage_id.map(lambda x: frm_to[x][0])
    df["to_port"] = df.voyage_id.map(lambda x: frm_to[x][1])
    port_rows = df.report_type == "PORT"
    df.loc[port_rows, "from_port"] = df.loc[port_rows, "to_port"]

    def scope(r):
        if r.report_type == "PORT":
            return 100 if PORTS.get(r.to_port, (0, 0, False))[2] else 0
        a, b = PORTS.get(r.from_port, (0, 0, False))[2], PORTS.get(r.to_port, (0, 0, False))[2]
        return 100 if a and b else (50 if a or b else 0)
    df["eu_scope_pct"] = df.apply(scope, axis=1)
    return df


# ---------------------------------------------------------------- raw formats
def dm(value, pos, neg):
    hemi = pos if value >= 0 else neg
    a = abs(value)
    d = int(a)
    m = (a - d) * 60
    width = 2 if pos == "N" else 3
    return f"{d:0{width}d}-{m:04.1f}{hemi}"


def dm_to_deg(text):
    d, rest = text.split("-")
    deg = int(d) + float(rest[:-1]) / 60
    return -deg if rest[-1] in "SW" else deg


def fmt(x, d):
    return "" if pd.isna(x) else f"{x:.{d}f}"


def write_portal(df, path, ship):
    out = pd.DataFrame({
        "Rpt ID": df.report_id, "Rev": df.revision, "Received (UTC)": df.received_utc.dt.strftime("%d-%b-%Y %H:%M"),
        "Vessel": df.vessel.str.upper(), "Report Date (UTC)": df.report_utc.dt.strftime("%d-%b-%Y %H:%M"), "Zone": df.utc_offset_h,
        "Rpt": df.report_type.map({"NOON": "N", "DEPARTURE": "D", "ARRIVAL": "A", "PORT": "P"}), "Voy": df.voyage_id,
        "From": df.from_port, "To": df.to_port, "Cond": df.condition.str[0], "Lat": df.lat, "Lon": df.lon, "Course": df.course_deg.astype("Int64"),
        "Fwd": df.draft_fwd_m, "Aft": df.draft_aft_m, "Cargo t": df.cargo_mt, "Hrs": df.steaming_hours, "Dist OG": df.distance_og_nm,
        "Dist TW": df.distance_tw_nm, "Spd OG": df.speed_og_kn, "Spd TW": df.speed_tw_kn, "RPM": df.rpm, "SHP kW": df.shaft_power_kw,
        "ME VLSFO": df.me_foc_mt.where(df.me_fuel == "VLSFO", 0), "ME MGO": df.me_foc_mt.where(df.me_fuel == "MGO", 0),
        "AE t": df.ae_foc_mt, "Blr t": df.blr_foc_mt, "LCV": df.lcv_mj_kg, "BF": df.wind_bf_rep, "Wind kn": df.wind_kn_rep,
        "Rel dir": df.wind_rel_dir_deg, "Wave m": df.wave_m_rep, "SST": df.sea_temp_c, "Depth": df.water_depth_m, "ROB": df.rob_mt,
        "Remarks": df.remarks})
    # ME fuel of a missing consumption stays missing in its own grade
    miss = df.me_foc_mt.isna()
    out.loc[miss & (df.me_fuel == "VLSFO"), "ME VLSFO"] = np.nan
    out.loc[miss & (df.me_fuel == "MGO"), "ME MGO"] = np.nan
    out.to_csv(path, index=False, lineterminator=EOL)


def write_agent(df, path):
    dash = lambda s, d, u="": s.map(lambda x: "-" if pd.isna(x) else f"{x:.{d}f}{u}")
    e = pd.DataFrame({
        "Report no": df.report_id, "Version": df.revision.map(lambda r: "ORIGINAL" if r == 1 else "CORRECTED"),
        "Date": df.report_utc.dt.strftime("%Y%m%d"), "Time UTC": df.report_utc.dt.strftime("%H%M"),
        "Received": df.received_utc.dt.strftime("%Y%m%d %H%M"),
        "Report": df.report_type.map({"NOON": "NOON REPORT", "DEPARTURE": "DEPARTURE NOTICE", "ARRIVAL": "ARRIVAL NOTICE", "PORT": "IN PORT"}),
        "Ship time": [f"{a:%H%M} ({int(z):+d})" for a, z in zip(df.report_smt, df.utc_offset_h)],
        "Voyage": df.voyage_id, "From": df.from_port, "To": df.to_port, "Status": df.condition.str.title(), "Cargo": dash(df.cargo_mt, 0, " t"),
        "Position": [f"{dm(a, 'N', 'S')} {dm(b, 'E', 'W')}" for a, b in zip(df.lat, df.lon)], "Course": dash(df.course_deg, 0),
        "Draft F/A": df.draft_fwd_m.map("{:.2f}".format) + "/" + df.draft_aft_m.map("{:.2f}".format),
        "Steaming": dash(df.steaming_hours, 2, " h"), "Distance": dash(df.distance_og_nm, 1, " nm"), "Log dist": dash(df.distance_tw_nm, 1, " nm"),
        "SOG": dash(df.speed_og_kn, 2, " kn"), "STW": dash(df.speed_tw_kn, 2, " kn"), "Revs": dash(df.rpm, 1),
        "Shaft power": dash(df.shaft_power_kw, 0, " kW"), "ME fuel": df.me_fuel + " " + dash(df.me_foc_mt, 2), "AE fuel": dash(df.ae_foc_mt, 2),
        "Boiler": dash(df.blr_foc_mt, 2), "LCV MJ/kg": dash(df.lcv_mj_kg, 2), "Wind": df.wind_bf_rep.map(lambda b: f"BF{b}"),
        "Wind kn": dash(df.wind_kn_rep, 0), "Wind rel": dash(df.wind_rel_dir_deg, 0), "Sea m": dash(df.wave_m_rep, 1),
        "SST": dash(df.sea_temp_c, 1), "Depth": dash(df.water_depth_m, 0, " m"), "ROB": dash(df.rob_mt, 1), "Comments": df.remarks})
    with open(path, "w", encoding="utf-8", newline="") as h:
        h.write(f"KITTIWAKE DAILY POSITION REPORT,,,{EOL}Exported by agent. Times UTC unless stated. Synthetic course data.,,,{EOL}")
        e.to_csv(h, index=False, lineterminator=EOL)


EMAIL_BODY = """VSL: {prefix} {name}
RPT TYPE: {rtype}{corr}
REPORT ID: {rid}
VOY NO: {voy}  FROM: {frm}  TO: {to}
DATE SMT: {smt}  ZONE: {zone}
POSN: {lat} {lon}
COURSE: {course}
CONDITION: {cond}  CARGO: {cargo} MT
DRAFT F/A: {fwd} / {aft} M
STEAMING TIME: {hrs} HRS
DIST OG: {dog} NM  DIST LOG: {dtw} NM
AVG SPD OG: {sog} KTS  AVG SPD LOG: {stw} KTS
AVG RPM: {rpm}
ME CONS: {mefuel} {me} MT
AE CONS: {aefuel} {ae} MT
BLR CONS: {blr} MT
LCV: {lcv} MJ/KG
ROB: {rob} MT
WIND: BF {bf} ({wkn} KTS) REL {wrel} DEG
SEA: {wave} M
SEA TEMP: {sst} C  DEPTH: {depth} M
REMARKS: {rem}

MASTER
"""


def write_email(df, folder, ship, v):
    folder.mkdir(parents=True, exist_ok=True)
    boxes = {}
    for r in df.itertuples():
        year = r.report_utc.year
        if year not in boxes:
            p = folder / f"{ship.lower()}_{year}.mbox"
            if p.exists():
                p.unlink()
            boxes[year] = mailbox.mbox(str(p))
        m = EmailMessage()
        corr = "  (CORRECTED)" if r.revision == 2 else ""
        subj_type = {"NOON": "NOON REPORT", "DEPARTURE": "DEPARTURE REPORT", "ARRIVAL": "ARRIVAL REPORT", "PORT": "PORT REPORT"}[r.report_type]
        m["From"] = f"master.{ship.lower()}@ship.example"
        m["To"] = "noon@ops.example"
        m["Subject"] = f"{v['prefix']} {ship.upper()} {subj_type} {r.report_smt:%d/%m/%Y}{' CORRECTED' if r.revision == 2 else ''}"
        m["Date"] = format_datetime(r.received_utc.tz_localize("UTC").to_pydatetime())
        m["Message-ID"] = f"<{r.report_id}.{r.revision}.{int(r.received_utc.timestamp())}@ship.example>"
        z = int(r.utc_offset_h)
        body = EMAIL_BODY.format(
            prefix=v["prefix"], name=ship.upper(), rtype=r.report_type, corr=corr, rid=r.report_id, voy=r.voyage_id,
            frm=r.from_port.upper(), to=r.to_port.upper(), smt=f"{r.report_smt:%d/%m/%Y %H%M}", zone=f"{z:+d}",
            lat=dm(r.lat, "N", "S"), lon=dm(r.lon, "E", "W"), course="---" if pd.isna(r.course_deg) else f"{int(r.course_deg):03d}",
            cond=r.condition, cargo=f"{r.cargo_mt:.0f}", fwd=f"{r.draft_fwd_m:.2f}", aft=f"{r.draft_aft_m:.2f}",
            hrs=fmt(r.steaming_hours, 2), dog=fmt(r.distance_og_nm, 1), dtw=fmt(r.distance_tw_nm, 1) or "NIL",
            sog=fmt(r.speed_og_kn, 2), stw=fmt(r.speed_tw_kn, 2) or "NIL", rpm=fmt(r.rpm, 1) or "NIL",
            mefuel=r.me_fuel, me=fmt(r.me_foc_mt, 2) or "NIL", aefuel=r.ae_fuel, ae=fmt(r.ae_foc_mt, 2), blr=fmt(r.blr_foc_mt, 2),
            lcv=fmt(r.lcv_mj_kg, 2), rob=fmt(r.rob_mt, 1) or "NIL", bf=int(r.wind_bf_rep), wkn=fmt(r.wind_kn_rep, 0),
            wrel=int(r.wind_rel_dir_deg), wave=fmt(r.wave_m_rep, 1), sst=fmt(r.sea_temp_c, 1), depth=fmt(r.water_depth_m, 0),
            rem=r.remarks.upper() if r.remarks else "NIL")
        m.set_content(body, cte="7bit")
        mm = mailbox.mboxMessage(m)
        mm.set_from(m["From"], r.received_utc.to_pydatetime().timetuple())
        boxes[year].add(mm)
    for b in boxes.values():
        b.flush()
        b.close()


def write_excel(df, folder, ship, v):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    folder.mkdir(parents=True, exist_ok=True)
    heads = [("Date (SMT)", None), ("Time", None), ("Zone", None), ("Report", None), ("Voyage", None), ("From", None), ("To", None),
             ("Cargo t", None), ("Lat", "Position"), ("Lon", "Position"),
             ("Course", None), ("Fwd", "Draft (m)"), ("Aft", "Draft (m)"), ("Hours", "Steaming"), ("Over ground", "Distance (nm)"),
             ("By log", "Distance (nm)"), ("SOG", "Speed (kn)"), ("Log", "Speed (kn)"), ("RPM", None), ("Shaft kW", None),
             ("ME", "Consumption (t)"), ("AE", "Consumption (t)"), ("Boiler", "Consumption (t)"), ("Fuel", None), ("LCV", None),
             ("BF", "Weather"), ("Wind kn", "Weather"), ("Rel. dir", "Weather"), ("Sea m", "Weather"), ("SST", None), ("Depth", None),
             ("ROB t", None), ("Cond.", None), ("Remarks", None)]
    for year, ydf in df.groupby(df.report_smt.dt.year):
        wb = Workbook()
        wb.remove(wb.active)
        for month, mdf in ydf.groupby(ydf.report_smt.dt.month):
            ws = wb.create_sheet(pd.Timestamp(year=year, month=month, day=1).strftime("%b %Y"))
            ncol = len(heads)
            ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
            ws.cell(1, 1, "MONTHLY ABSTRACT OF NOON REPORTS").font = Font(bold=True, size=14)
            ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=6)
            ws.cell(2, 1, f"Vessel: {v['prefix']} {ship.upper()}    IMO {v['imo']}")
            ws.merge_cells(start_row=2, start_column=7, end_row=2, end_column=12)
            ws.cell(2, 7, f"Month: {pd.Timestamp(year=year, month=month, day=1):%B %Y}")
            ws.merge_cells(start_row=3, start_column=1, end_row=3, end_column=ncol)
            ws.cell(3, 1, "All times ship's mean time (SMT). Compiled on board from the daily reports. Synthetic course data.")
            col = 1
            while col <= ncol:
                grp = heads[col - 1][1]
                span = 1
                while grp and col + span <= ncol and heads[col + span - 1][1] == grp:
                    span += 1
                if grp:
                    ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + span - 1)
                    ws.cell(5, col, grp).alignment = Alignment(horizontal="center")
                    for k in range(span):
                        ws.cell(6, col + k, heads[col + k - 1][0])
                else:
                    ws.merge_cells(start_row=5, start_column=col, end_row=6, end_column=col)
                    ws.cell(5, col, heads[col - 1][0])
                col += span
            r0 = 7
            for k, r in enumerate(mdf.itertuples()):
                vals = [r.report_smt.to_pydatetime().date(), r.report_smt.strftime("%H:%M"), int(r.utc_offset_h), r.report_type, r.voyage_id,
                        r.from_port, r.to_port, r.cargo_mt, r.lat, r.lon, None if pd.isna(r.course_deg) else int(r.course_deg), r.draft_fwd_m, r.draft_aft_m, r.steaming_hours,
                        r.distance_og_nm, r.distance_tw_nm, r.speed_og_kn, r.speed_tw_kn, r.rpm, r.shaft_power_kw, r.me_foc_mt,
                        r.ae_foc_mt, r.blr_foc_mt, r.me_fuel, r.lcv_mj_kg, int(r.wind_bf_rep), r.wind_kn_rep, int(r.wind_rel_dir_deg),
                        r.wave_m_rep, r.sea_temp_c, r.water_depth_m, r.rob_mt, r.condition, r.remarks or None]
                for c, x in enumerate(vals, 1):
                    if isinstance(x, float) and math.isnan(x):
                        x = None
                    cell = ws.cell(r0 + k, c, x)
                    if c == 1:
                        cell.number_format = "dd/mm/yyyy"
            last = r0 + len(mdf)
            ws.cell(last + 1, 1, "TOTAL").font = Font(bold=True)
            for c in (14, 15, 16, 21, 22, 23):
                L = ws.cell(6, c).column_letter
                ws.cell(last + 1, c, f"=SUM({L}{r0}:{L}{last - 1})")
            ws.cell(last + 3, 1, "Master's signature: ____________________")
        wb.properties.creator = "Synthetic course data"
        fixed = pd.Timestamp("2026-07-01").to_pydatetime()
        wb.properties.created = fixed
        wb.properties.modified = fixed
        wb.save(folder / f"{ship.lower()}_{year}.xlsx")


def write_json_api(df, path, ship, v):
    reps = []
    for r in df.itertuples():
        cons = [dict(consumer="ME", fuel=r.me_fuel, mt=None if pd.isna(r.me_foc_mt) else round(r.me_foc_mt, 2)),
                dict(consumer="AE", fuel=r.ae_fuel, mt=round(r.ae_foc_mt, 2)),
                dict(consumer="BOILER", fuel=r.ae_fuel, mt=round(r.blr_foc_mt, 2))]
        num = lambda x, d: None if pd.isna(x) else round(float(x), d)
        reps.append(dict(
            id=r.report_id, revision=int(r.revision), received=r.received_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), type=r.report_type,
            time=dict(utc=r.report_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), smt=r.report_smt.strftime("%Y-%m-%dT%H:%M"), utc_offset_h=int(r.utc_offset_h)),
            voyage=dict(id=r.voyage_id, from_port=r.from_port, to_port=r.to_port, condition=r.condition, cargo_mt=num(r.cargo_mt, 0)),
            position=dict(lat=num(r.lat, 3), lon=num(r.lon, 3), course_deg=num(r.course_deg, 0)),
            draught=dict(fwd_m=num(r.draft_fwd_m, 2), aft_m=num(r.draft_aft_m, 2)),
            navigation=dict(steaming_h=num(r.steaming_hours, 2), distance_og_nm=num(r.distance_og_nm, 1), distance_log_nm=num(r.distance_tw_nm, 1),
                            sog_kn=num(r.speed_og_kn, 2), log_speed_kn=num(r.speed_tw_kn, 2)),
            engine=dict(rpm=num(r.rpm, 1), shaft_power_kw=num(r.shaft_power_kw, 0)),
            consumption=cons, fuel=dict(lcv_mj_kg=num(r.lcv_mj_kg, 2), rob_mt=num(r.rob_mt, 1)),
            weather=dict(beaufort=int(r.wind_bf_rep), wind_kn=num(r.wind_kn_rep, 0), wind_rel_deg=int(r.wind_rel_dir_deg),
                         sea_m=num(r.wave_m_rep, 1), sea_temp_c=num(r.sea_temp_c, 1), depth_m=num(r.water_depth_m, 0)),
            remarks=r.remarks or None))
    doc = dict(source="Fleet reporting platform export (synthetic)", exported="2026-07-01T06:00:00Z",
               vessel=dict(name=f"{v['prefix']} {ship.upper()}", imo=v["imo"]), reports=reps)
    with open(path, "w", encoding="utf-8", newline="") as h:
        json.dump(doc, h, indent=1)
        h.write("\n")


def write_fixed_width(df, path, ship, v):
    """A legacy reporting system's print file: fixed columns, page headers every 50 lines."""
    spec = [("SMT DATE", 10), ("TIME", 5), ("ZN", 3), ("TYP", 3), ("VOYAGE", 8), ("LAT", 8), ("LON", 9), ("CRS", 3),
            ("DFWD", 5), ("DAFT", 5), ("HRS", 5), ("DIST", 5), ("LOGD", 5), ("SOG", 5), ("LOGS", 5), ("RPM", 5),
            ("SHP", 6), ("MEFO", 6), ("AEFO", 5), ("BLR", 4), ("F", 1), ("LCV", 5), ("BF", 2), ("WAVE", 4), ("ROB", 7), ("C", 1)]
    head = " ".join(f"{n:>{w}}" for n, w in spec)
    lines, page = [], 1
    rows = list(df.itertuples())
    for k in range(0, len(rows), 50):
        lines.append(f"{v['prefix']} {ship.upper():<20} ABSTRACT OF DAILY REPORTS                 PAGE {page:4d}")
        lines.append("LAT/LON DDMM.M, ZN = HOURS AHEAD OF GMT, F: V=VLSFO M=MGO, C: L=LADEN B=BALLAST, BLANK = NOT REPORTED")
        lines.append(head)
        lines.append("-" * len(head))
        for r in rows[k:k + 50]:
            def f(x, w, d):
                return " " * w if pd.isna(x) else f"{x:{w}.{d}f}"
            lat = f"{abs(int(r.lat)) * 100 + (abs(r.lat) % 1) * 60:6.1f}{'N' if r.lat >= 0 else 'S'}"
            lon = f"{abs(int(r.lon)) * 100 + (abs(r.lon) % 1) * 60:7.1f}{'E' if r.lon >= 0 else 'W'}"
            cells = [r.report_smt.strftime("%d.%m.%Y"), r.report_smt.strftime("%H%M").rjust(5), f"{int(r.utc_offset_h):+3d}",
                     {"NOON": "NON", "DEPARTURE": "DEP", "ARRIVAL": "ARR", "PORT": "PRT"}[r.report_type], f"{r.voyage_id:>8}",
                     f"{lat:>8}", f"{lon:>9}", "   " if pd.isna(r.course_deg) else f"{int(r.course_deg):3d}", f(r.draft_fwd_m, 5, 2),
                     f(r.draft_aft_m, 5, 2), f(r.steaming_hours, 5, 1), f(r.distance_og_nm, 5, 0), f(r.distance_tw_nm, 5, 0),
                     f(r.speed_og_kn, 5, 2), f(r.speed_tw_kn, 5, 2), f(r.rpm, 5, 1), f(r.shaft_power_kw, 6, 0), f(r.me_foc_mt, 6, 2),
                     f(r.ae_foc_mt, 5, 2), f(r.blr_foc_mt, 4, 1), r.me_fuel[0], f(r.lcv_mj_kg, 5, 2), f"{int(r.wind_bf_rep):2d}",
                     f(r.wave_m_rep, 4, 1), f(r.rob_mt, 7, 1), r.condition[0]]
            lines.append(" ".join(cells))
        lines.append("\f")
        page += 1
    with open(path, "w", encoding="ascii", newline="") as h:
        h.write(EOL.join(lines) + EOL)


# ---------------------------------------------------------------- logger and documents
def write_logger(sim, folder, rng):
    """Five-minute logger record for one ship, July 2025 to June 2026, with the faults of real loggers."""
    h = pd.DataFrame(sim.hours)
    h = h[(h.t >= "2025-07-01") & (h.t < "2026-07-01")].reset_index(drop=True)
    recs = []
    for r in h.itertuples():
        n = 12
        ts = pd.date_range(r.t, periods=n, freq="5min")
        if r.at_sea:
            p = r.p * (1 + rng.normal(0, 0.012, n))
            stw = r.stw + r.voy_log + sim.v["log_bias"] + rng.normal(0, 0.05, n)
            sog = r.sog + rng.normal(0, 0.06, n)
            rpm = r.stw * (1852 / 60) / (sim.v["pitch"] * (1 - (0.14 + 0.45 * (r.F * r.prop - 1)))) + rng.normal(0, 0.2, n)
            foc = p * r.sfoc / 1000 * 42.7 / r.lcv * (1 + sim.v["foc_bias"]) + rng.normal(0, 8, n)
            hdg = (r.heading + rng.normal(0, 1.5, n)) % 360
            rud = rng.normal(0, 1.2, n)
        else:
            p = np.zeros(n); stw = np.abs(rng.normal(0, 0.03, n)); sog = np.abs(rng.normal(0, 0.03, n))
            rpm = np.zeros(n); foc = np.zeros(n); hdg = np.full(n, np.nan); rud = np.zeros(n)
        recs.append(pd.DataFrame(dict(true_utc=ts, lat=r.lat, lon=r.lon, heading_deg=hdg, stw_kn=stw, sog_kn=sog, rpm=rpm,
                                      shaft_power_kw=p, me_foc_kg_h=foc, rudder_deg=rud)))
    a = pd.concat(recs, ignore_index=True)
    truth = []
    # clock drift: the logger clock gains 1.8 s per day and is reset to GPS time on the first of each month
    days = (a.true_utc - a.true_utc.dt.to_period("M").dt.start_time).dt.total_seconds() / 86400
    offset_s = 1.8 * days
    # in February 2026 the monthly reset fails, and the drift runs on for two months
    feb = (a.true_utc >= "2026-02-01") & (a.true_utc < "2026-04-01")
    offset_s[feb] = 1.8 * (a.true_utc[feb] - pd.Timestamp("2026-01-01")).dt.total_seconds() / 86400
    a.insert(0, "timestamp", (a.true_utc + pd.to_timedelta(offset_s.round(0), unit="s")))
    truth.append(dict(kind="clock_drift", start="2025-07-01", end="2026-06-30", detail="gains 1.8 s per day, reset monthly; reset missed on 2026-02-01 and 2026-03-01"))
    # gaps: logger off line
    for s, e in [("2025-09-14 03:00", "2025-09-16 21:00"), ("2026-01-08 10:00", "2026-01-08 16:35"), ("2026-04-22 00:00", "2026-04-27 00:00")]:
        a = a[~((a.true_utc >= s) & (a.true_utc < e))]
        truth.append(dict(kind="gap", start=s, end=e, detail="logger off line, no records"))
    # frozen speed log
    s, e = pd.Timestamp("2025-11-03 06:00"), pd.Timestamp("2025-11-05 14:00")
    m = (a.true_utc >= s) & (a.true_utc < e)
    a.loc[m, "stw_kn"] = a.loc[m, "stw_kn"].iloc[0] if m.any() else np.nan
    truth.append(dict(kind="frozen_sensor", start=str(s), end=str(e), detail="stw_kn holds its last value"))
    # torque meter dropouts
    idx = rng.choice(a.index, 300, replace=False)
    a.loc[idx, "shaft_power_kw"] = np.nan
    truth.append(dict(kind="dropouts", start="", end="", detail="300 isolated missing shaft power samples"))
    a = a.drop(columns="true_utc")
    for c, d in [("lat", 4), ("lon", 4), ("heading_deg", 1), ("stw_kn", 2), ("sog_kn", 2), ("rpm", 1), ("shaft_power_kw", 0),
                 ("me_foc_kg_h", 0), ("rudder_deg", 1)]:
        a[c] = a[c].round(d)
    a.insert(1, "vessel", "Shearwater")
    folder.mkdir(parents=True, exist_ok=True)
    a.to_parquet(folder / "shearwater_logger_5min.parquet", index=False, compression="zstd")
    return pd.DataFrame(truth)


AREAS = [("vertical sides", 0.0), ("boot-top", 0.8), ("flat bottom", -0.3), ("bilge keels and turn of bilge", 0.4),
         ("rudder", 0.6), ("propeller", 0.3), ("sea chest gratings", 1.0)]
RATING_WORDS = {0: "clean, no fouling", 1: "slime only (microfouling)", 2: "light macrofouling, isolated patches",
                3: "medium macrofouling, multiple patches", 4: "heavy macrofouling, large patches"}


def rating(F, offset, rng):
    x = (F - 1) / 0.04 + offset + rng.normal(0, 0.3)
    return int(np.clip(round(x), 0, 4))


def write_documents(events, folder, rng):
    folder.mkdir(parents=True, exist_ok=True)
    truth = []
    k = 0
    for e in events.itertuples():
        if e.event not in ("UW_INSPECTION", "UW_HULL_CLEAN", "DRYDOCK_RECOAT") or not e.disclosed:
            continue
        k += 1
        F_before = e.F_before
        rid = f"INSP-{k:03d}"
        date = pd.Timestamp(e.time_utc).date()
        v = SHIPS[e.vessel]
        lines = [f"UNDERWATER INSPECTION REPORT {rid}", "",
                 f"Vessel: {v['prefix']} {e.vessel}   IMO {v['imo']}", f"Location: {e.port}   Date: {date:%d %B %Y}",
                 "Contractor: Synthetic Diving Services (course data)", "",
                 "Visibility on the day was " + rng.choice(["good, about 6 m", "moderate, 3 to 4 m", "poor, under 2 m in places"]) + ".", ""]
        if e.event == "DRYDOCK_RECOAT":
            lines[0] = f"DRY-DOCK HULL CONDITION SURVEY {rid}"
            lines[5] = "Surveyed in dry dock before blasting, by the coating manufacturer's representative."
        for area, off in AREAS:
            r = rating(F_before, off, rng)
            cover = {0: 0, 1: int(rng.integers(40, 100)), 2: int(rng.integers(1, 16)), 3: int(rng.integers(16, 41)), 4: int(rng.integers(41, 96))}[r]
            words = RATING_WORDS[r]
            if r == 0:
                text = f"{area.capitalize()}: {words}."
            elif r == 1:
                text = f"{area.capitalize()}: {words} over about {cover} per cent of the area; no hard growth seen."
            else:
                kinds = rng.choice(["barnacles", "tubeworms", "weed", "barnacles and tubeworms", "green weed and small barnacles"])
                text = f"{area.capitalize()}: {words}, {kinds}, estimated {cover} per cent coverage."
            if area == "propeller":
                text += f" Surface roughness Rubert {rng.choice(['B', 'C', 'D', 'E'])}."
            lines.append(text)
            truth.append(dict(document=rid, vessel=e.vessel, date=str(date), event=e.event, area=area, fouling_rating=r, coverage_pct=cover))
        lines += ["", "Fouling ratings follow the scale of IMO resolution MEPC.378(80): 0 no fouling, 1 microfouling,",
                  "2 light (1 to 15 per cent macrofouling cover), 3 medium (16 to 40) and 4 heavy (41 to 100).", ""]
        if e.event == "UW_HULL_CLEAN":
            lines.append("The hull was cleaned after the inspection, with capture of removed material. Propeller polished.")
        elif e.event == "UW_INSPECTION":
            lines.append("Inspection only. No cleaning carried out.")
        else:
            lines.append("Hull blasted and recoated after the survey.")
        lines += ["", "Signed for the contractor"]
        with open(folder / f"{rid}_{e.vessel.lower()}_{date:%Y%m%d}.txt", "w", encoding="utf-8", newline="") as h:
            h.write(EOL.join(lines) + EOL)
    return pd.DataFrame(truth)


# ---------------------------------------------------------------- main
def main(out):
    data, truth_dir = out / "data" / "fleet", out / "truth" / "fleet"
    raw = data / "raw"
    for p in (data, truth_dir, raw):
        p.mkdir(parents=True, exist_ok=True)
    all_rows, all_truth, all_err, all_res, all_events, all_bunk, all_daily = [], [], [], [], [], [], []
    hindcasts = {}
    sims = {}
    for k, (name, v) in enumerate(SHIPS.items(), 1):
        sim = Sim(name, v, k, SEED).run()
        sims[name] = sim
        df, tr = aggregate(sim)
        df = add_ports(df, sim)
        rng = np.random.default_rng([SEED, k, 99])
        joins = pd.Timestamp(v["joins"])
        keep = (df.report_utc >= joins) & (df.report_utc <= FLEET_END)
        df, tr = df[keep].reset_index(drop=True), tr[keep].reset_index(drop=True)
        df.insert(0, "report_id", [f"{name[:3].upper()}{i:05d}" for i in range(1, len(df) + 1)])
        tr.insert(0, "report_id", df.report_id)
        df["revision"] = 1
        df["received_utc"] = (df.report_utc + pd.to_timedelta(rng.uniform(0.3, 5.0, len(df)), unit="h")).dt.round("min")
        all_truth.append(tr)
        clean = df.copy()
        df, err = inject(df, rng, v)
        if v["fmt"] != "excel_monthly":
            df, res = resubmit(df, rng)
            all_res.append(res)
            df, dup = duplicate(df, rng)
            err = pd.concat([err, dup], ignore_index=True)
        all_err.append(err.assign(vessel=name))
        df = df[COLUMNS]
        if v["fmt"] in ("email", "agent_csv"):
            # these formats give positions in degrees and tenths of minutes; hold the same precision here
            for c, (pos, neg) in (("lat", ("N", "S")), ("lon", ("E", "W"))):
                df[c] = df[c].map(lambda x: round(dm_to_deg(dm(x, pos, neg)), 3))
        if v["fmt"] == "excel_monthly":
            df["received_utc"] = pd.NaT    # a monthly abstract records no receipt times
        all_rows.append((df, clean[COLUMNS]))
        # raw format of this ship
        if v["fmt"] == "portal_csv":
            write_portal(df, raw / f"{name.lower()}_vessel_portal.csv", name)
        elif v["fmt"] == "agent_csv":
            write_agent(df, raw / f"{name.lower()}_agent_report.csv")
        elif v["fmt"] == "email":
            write_email(df, raw / "email", name, v)
        elif v["fmt"] == "excel_monthly":
            write_excel(df, raw / "excel", name, v)
        elif v["fmt"] == "json_api":
            write_json_api(df, raw / f"{name.lower()}_platform_export.json", name, v)
        elif v["fmt"] == "fixed_width":
            write_fixed_width(df, raw / f"{name.lower()}_legacy_abstract.txt", name, v)
        hc = [x for x in sim.hindcast if joins <= pd.Timestamp(x["time_utc"]).tz_localize(None) <= FLEET_END]
        hindcasts[name] = hc
        ev = pd.DataFrame(sim.truth_events)
        if len(ev):
            all_events.append(ev[ev.time_utc >= joins])
        bk = pd.DataFrame(sim.bunkers)
        if len(bk):
            all_bunk.append(bk[pd.to_datetime(bk.stem_date) >= joins])
        hd = pd.DataFrame(sim.hours)
        hd = hd[(hd.t >= joins) & (hd.t <= FLEET_END)]
        daily = hd.assign(date=hd.t.dt.strftime("%Y-%m-%d")).groupby("date").agg(F=("F", "mean"), propeller_factor=("prop", "mean")).reset_index()
        daily.insert(0, "vessel", name)
        daily["F"] = daily.F.round(5)
        daily["propeller_factor"] = daily.propeller_factor.round(4)
        all_daily.append(daily)

    # The harmonised file holds the ships already in management. MV Razorbill, taken over on 1 July 2025,
    # exists only in its legacy format: bringing it in is the capstone exercise of Book 2.
    fleet = pd.concat([d for d, _ in all_rows], ignore_index=True)
    fleet = fleet[fleet.vessel != "Razorbill"].reset_index(drop=True)
    clean = pd.concat([c for _, c in all_rows], ignore_index=True)
    dt = lambda s: s.dt.strftime("%Y-%m-%d %H:%M")
    for d in (fleet, clean):
        for c in ("received_utc", "report_utc", "report_smt"):
            d[c] = dt(d[c])
        d["course_deg"] = d.course_deg.astype("Int64")
    fleet.to_csv(data / "noon_reports_fleet.csv", index=False, lineterminator=EOL)
    clean.to_csv(truth_dir / "noon_reports_fleet_clean.csv", index=False, lineterminator=EOL)
    tr = pd.concat(all_truth, ignore_index=True)
    tr["report_utc"] = dt(tr.report_utc)
    tr.to_csv(truth_dir / "truth_reports.csv", index=False, lineterminator=EOL)
    pd.concat(all_daily, ignore_index=True).to_csv(truth_dir / "truth_daily.csv", index=False, lineterminator=EOL)
    err = pd.concat(all_err, ignore_index=True)
    err[["vessel", "report_id", "error_type", "column", "original_value"]].to_csv(truth_dir / "injected_errors.csv", index=False, lineterminator=EOL)
    res = pd.concat(all_res, ignore_index=True)
    for c in ("first_received_utc", "corrected_received_utc"):
        res[c] = dt(res[c])
    res.to_csv(truth_dir / "resubmissions.csv", index=False, lineterminator=EOL)

    # hindcast feed, one JSON file per ship
    hc_dir = data / "hindcast"
    hc_dir.mkdir(exist_ok=True)
    for name, recs in hindcasts.items():
        doc = dict(provider="Synthetic Metocean (course data)", vessel=f"{SHIPS[name]['prefix']} {name.upper()}", imo=SHIPS[name]["imo"],
                   interval_h=6, conventions=dict(wind="m/s, components towards which the air moves (u east, v north)",
                                                  current="m/s, components towards which the water moves",
                                                  waves="significant height in m, direction from which waves come, degrees true, peak period in s",
                                                  position="the ship's position from AIS at the stated time"),
                   records=[{k: x[k] for k in x if k != "vessel"} for x in recs])
        with open(hc_dir / f"{name.lower()}_hindcast.json", "w", encoding="utf-8", newline="") as h:
            json.dump(doc, h, separators=(",", ":"))
            h.write("\n")

    # events, maintenance log (disclosed only) and hidden events
    ev = pd.concat(all_events, ignore_index=True).sort_values(["vessel", "time_utc"])
    # fouling condition just before each event, for the inspection documents
    daily = pd.concat(all_daily, ignore_index=True)
    fb = []
    for e in ev.itertuples():
        d = daily[(daily.vessel == e.vessel) & (daily.date < pd.Timestamp(e.time_utc).strftime("%Y-%m-%d"))]
        fb.append(float(d.F.iloc[-1]) if len(d) else float(SHIPS[e.vessel]["f0"]))
    ev["F_before"] = fb
    docs = write_documents(ev, data / "documents", np.random.default_rng([SEED, 500]))
    docs.to_csv(truth_dir / "inspection_ratings.csv", index=False, lineterminator=EOL)
    ml = ev[ev.disclosed].assign(event_date=pd.to_datetime(ev.time_utc).dt.strftime("%Y-%m-%d"))[["vessel", "event_date", "event", "port"]]
    ml = ml.rename(columns={"event": "event_type"})
    extra = [dict(vessel="Gannet", event_date="2025-01-20", event_type="TORQUE_METER_RECALIBRATED", port=""),
             dict(vessel="Kittiwake", event_date="2025-04-18", event_type="SPEED_LOG_REPAIRED", port=""),
             dict(vessel="Puffin", event_date="2024-09-25", event_type="ME_FUEL_VALVES_OVERHAULED", port="")]
    ml = pd.concat([ml, pd.DataFrame(extra)], ignore_index=True).sort_values(["vessel", "event_date"])
    ml.to_csv(data / "maintenance_log_fleet.csv", index=False, lineterminator=EOL)
    evt = ev.assign(time_utc=pd.to_datetime(ev.time_utc).dt.strftime("%Y-%m-%d %H:%M"))
    evt[["vessel", "time_utc", "event", "port", "disclosed", "F_before", "F_after"]].round(5).to_csv(truth_dir / "events.csv", index=False, lineterminator=EOL)
    hid = []
    for k, (a, b) in HIDDEN.items():
        ship, kind = k.split("_", 1)
        e = ev[ev.vessel == ship]
        if kind == "idle":
            a, b = (str(pd.Timestamp(x).date()) for x in sims[ship].hidden["idle"])
        elif kind == "propeller_damage":
            a = str(pd.Timestamp(e[e.event == "PROPELLER_DAMAGE"].time_utc.iloc[0]).date())
            b = str(pd.Timestamp(e[(e.event == "DRYDOCK_RECOAT") & (e.time_utc > a)].time_utc.iloc[0]).date())
        elif kind == "uw_clean":
            a = b = str(pd.Timestamp(e[(e.event == "UW_HULL_CLEAN") & (~e.disclosed)].time_utc.iloc[0]).date())
        hid.append(dict(vessel=ship, event=kind, start=a, end=b))
    pd.DataFrame(hid).to_csv(truth_dir / "hidden_events.csv", index=False, lineterminator=EOL)

    bk = pd.concat(all_bunk, ignore_index=True)
    bk.drop(columns=["received_mt", "note"]).to_csv(data / "bunker_log_fleet.csv", index=False, lineterminator=EOL)
    bk.to_csv(truth_dir / "bunker_log_truth.csv", index=False, lineterminator=EOL)

    # logger record
    lt = write_logger(sims["Shearwater"], data / "logger", np.random.default_rng([SEED, 600]))
    lt.to_csv(truth_dir / "logger_faults.csv", index=False, lineterminator=EOL)

    # ship particulars, hydrostatics, reference curves, shop tests, ports
    parts, hy, ref, shop = [], [], [], []
    rr = np.random.default_rng([SEED, 700])
    for name, v in SHIPS.items():
        parts.append(dict(vessel=name, prefix=v["prefix"], imo_fictional=v["imo"], ship_type=v["type"], sister_of=next((b for b in g.VESSELS if g.VESSELS[b]["lbp"] == v["lbp"] and g.VESSELS[b]["mcr"] == v["mcr"]), ""),
                          dwt=v["dwt"], gt=v["gt"], teu=v["teu"], lbp_m=v["lbp"], beam_m=v["b"], design_draft_m=v["td"], ballast_draft_m=v["tb"],
                          l_bwl_m=v["l_bwl"], mcr_kw=v["mcr"], rpm_at_mcr=v["rpm_mcr"], propeller_pitch_m=v["pitch"],
                          transverse_area_laden_m2=v["a_t_laden"], transverse_area_ballast_m2=v["a_t_ballast"], propulsive_eff=v["eta_d"],
                          shaft_power_meter="yes" if v["has_power"] else "no", report_format=v["fmt"], in_management_from=v["joins"]))
        for tt in np.arange(v["tb"] - 2.0, v["td"] + 2.01, 0.5):
            hy.append(dict(vessel=name, mean_draft_m=round(float(tt), 2), displacement_t=round(float(g.displacement(v, tt)), 0)))
        for cond, tt, trm, src, bias, vc in [("LADEN", v["td"], 0.0, "model_test", 0.97, v["laden_kn"]),
                                             ("BALLAST", v["tb"], -2.4, "sea_trial_iso15016", 1.00, v["ballast_kn"])]:
            disp = g.displacement(v, tt)
            for s in np.arange(vc - 4.0, vc + 2.01, 1.0):
                ref.append(dict(vessel=name, condition=cond, source=src, mean_draft_m=round(tt, 2), displacement_t=round(float(disp), 0), trim_m=trm,
                                speed_kn=round(float(s), 1), power_kw=round(float(g.p_clean(v, s, disp, trm) * bias * (1 + rr.normal(0, 0.004))), 0)))
        for l in (25, 50, 75, 85, 100):
            shop.append(dict(vessel=name, load_pct=l, power_kw=round(v["mcr"] * l / 100), rpm=round(v["rpm_mcr"] * (l / 100) ** (1 / 3), 1),
                             sfoc_iso_g_kwh=round(float(g.sfoc_iso(v, l / 100)), 1)))
    pd.DataFrame(parts).to_csv(data / "vessel_particulars_fleet.csv", index=False, lineterminator=EOL)
    pd.DataFrame(hy).to_csv(data / "hydrostatics_fleet.csv", index=False, lineterminator=EOL)
    pd.DataFrame(ref).to_csv(data / "reference_curves_fleet.csv", index=False, lineterminator=EOL)
    pd.DataFrame(shop).to_csv(data / "engine_shop_test_fleet.csv", index=False, lineterminator=EOL)
    pd.DataFrame([dict(port=p, lat=a[0], lon=a[1], eu_eea=a[2], emission_control_area=a[4]) for p, a in PORTS.items()]).to_csv(
        data / "ports.csv", index=False, lineterminator=EOL)
    print(fleet.groupby(["vessel", "report_type"]).size().unstack())
    print("errors", err.error_type.value_counts().to_dict())
    print("resubmissions", len(res), "hindcast records", sum(len(x) for x in hindcasts.values()), "documents", docs.document.nunique())


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate the fleet extension (dataset version 2).")
    ap.add_argument("--out", type=Path, default=ROOT, help="folder to receive data/fleet and truth/fleet (default: this repository)")
    main(ap.parse_args().out)
