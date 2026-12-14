"""Reader for MV Razorbill's legacy abstract of daily reports, a fixed-width print (Chapter 17)."""
import numpy as np
import pandas as pd

FIELDS = {"SMT DATE": "date", "TIME": "time", "ZN": "zone", "TYP": "report_type", "VOYAGE": "voyage_id",
          "LAT": "lat", "LON": "lon", "CRS": "course_deg", "DFWD": "draft_fwd_m", "DAFT": "draft_aft_m",
          "HRS": "steaming_hours", "DIST": "distance_og_nm", "LOGD": "distance_tw_nm", "SOG": "speed_og_kn",
          "LOGS": "speed_tw_kn", "RPM": "rpm", "SHP": "shaft_power_kw", "MEFO": "me_foc_mt",
          "AEFO": "ae_foc_mt", "BLR": "blr_foc_mt", "F": "fuel", "LCV": "lcv_mj_kg", "BF": "wind_bf_rep",
          "WAVE": "wave_m_rep", "ROB": "rob_mt", "C": "condition"}
TYPES = {"NON": "NOON", "ARR": "ARRIVAL", "DEP": "DEPARTURE", "PRT": "PORT"}
FUELS = {"V": "VLSFO", "M": "MGO"}
CONDITIONS = {"L": "LADEN", "B": "BALLAST"}


def column_ends(heading):
    """Each field ends where its right-aligned heading ends; returns (start, end) pairs."""
    ends, position = [], 0
    for name in FIELDS:
        position = heading.index(name, position) + len(name)
        ends.append(position)
    return list(zip([0] + ends[:-1], ends))


def degrees(text):
    """DDMM.M or DDDMM.M with a hemisphere letter, as decimal degrees."""
    value = pd.to_numeric(text.str[:-1])
    whole = np.floor(value / 100)
    sign = np.where(text.str[-1].isin(["S", "W"]), -1, 1)
    return sign * (whole + (value - 100 * whole) / 60)


def read_abstract(path, vessel):
    with open(path, encoding="ascii") as file:
        lines = file.read().splitlines()
    heading = next(line for line in lines if "SMT DATE" in line)
    spans = column_ends(heading)
    body = [line for line in lines if line[:10].count(".") == 2 and line[:2].isdigit()]
    raw = pd.DataFrame([[line[a:b].strip() for a, b in spans] for line in body], columns=list(FIELDS.values()))
    raw = raw.replace("", np.nan)

    smt = pd.to_datetime(raw["date"] + " " + raw["time"], format="%d.%m.%Y %H%M")
    zone = pd.to_numeric(raw["zone"])
    table = pd.DataFrame({"vessel": vessel, "report_type": raw["report_type"].map(TYPES),
                          "report_utc": smt - pd.to_timedelta(zone, unit="h"), "report_smt": smt,
                          "utc_offset_h": zone, "voyage_id": raw["voyage_id"],
                          "condition": raw["condition"].map(CONDITIONS),
                          "lat": degrees(raw["lat"]), "lon": degrees(raw["lon"])})
    for column in ["course_deg", "draft_fwd_m", "draft_aft_m", "steaming_hours", "distance_og_nm",
                   "distance_tw_nm", "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt",
                   "ae_foc_mt", "blr_foc_mt", "lcv_mj_kg", "wind_bf_rep", "wave_m_rep", "rob_mt"]:
        table[column] = pd.to_numeric(raw[column])
    table["me_fuel"] = table["ae_fuel"] = raw["fuel"].map(FUELS)
    unknown = raw.loc[table["report_type"].isna() & raw["report_type"].notna(), "report_type"]
    if len(unknown):
        raise ValueError(f"unknown report types {sorted(set(unknown))}")

    # where two lines share a time, the second is the corrected report
    table = table.drop_duplicates(subset="report_utc", keep="last").reset_index(drop=True)
    table.insert(0, "report_id", [f"RAZ{n:05d}" for n in range(1, len(table) + 1)])
    return table


def nearest_port(lat, lon, ports):
    """Name of the port in the list nearest to a position, by distance on a flat chart scaled for latitude."""
    east = (ports["lon"] - lon) * np.cos(np.radians(lat))
    return ports.loc[np.hypot(ports["lat"] - lat, east).idxmin(), "port"]


def add_ports(table, ports, first_origin, open_voyages):
    """Ports of each voyage and the EU scope of each report, which the abstract does not give.

    A voyage ends at the port nearest its arrival report and begins where the previous voyage ended.
    The abstract opens at sea, so the first voyage's origin is supplied from outside it, and so is the
    destination of any voyage not yet ended, from the ship's departure message.
    """
    arrivals = table[table["report_type"] == "ARRIVAL"]
    last_arrival = arrivals.groupby("voyage_id").last()
    destination = {v: nearest_port(r["lat"], r["lon"], ports) for v, r in last_arrival.iterrows()}
    destination.update(open_voyages)
    voyages = list(dict.fromkeys(table["voyage_id"]))
    origin = dict(zip(voyages, [first_origin] + [destination.get(v) for v in voyages[:-1]]))
    table = table.assign(from_port=table["voyage_id"].map(origin), to_port=table["voyage_id"].map(destination))
    in_port = table["report_type"] == "PORT"
    alongside = table.loc[in_port]
    here = [nearest_port(lat, lon, ports) for lat, lon in zip(alongside["lat"], alongside["lon"])]
    table.loc[in_port, "from_port"] = table.loc[in_port, "to_port"] = here
    eu = ports.set_index("port")["eu_eea"]
    ends_in_eu = table["from_port"].map(eu).astype("boolean").fillna(False).astype(int) + \
        table["to_port"].map(eu).astype("boolean").fillna(False).astype(int)
    table["eu_scope_pct"] = np.where(in_port, 100 * ends_in_eu // 2, 50 * ends_in_eu)
    return table
