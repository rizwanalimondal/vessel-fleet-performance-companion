"""Read the three raw exports in the companion data into one schema (Chapter 3)."""
import numpy as np
import pandas as pd

TYPES = {"D": "DEPARTURE", "N": "NOON", "A": "ARRIVAL", "P": "PORT",
         "DEPARTURE NOTICE": "DEPARTURE", "NOON REPORT": "NOON", "ARRIVAL NOTICE": "ARRIVAL", "IN PORT": "PORT"}
COND = {"L": "LADEN", "B": "BALLAST", "Laden": "LADEN", "Ballast": "BALLAST", "CHARGE": "LADEN", "LEGE": "BALLAST"}
COLS = ["vessel", "report_utc", "report_type", "voyage_id", "condition", "draft_fwd_m", "draft_aft_m",
        "steaming_hours", "distance_og_nm", "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw",
        "me_foc_mt", "ae_foc_mt", "blr_foc_mt", "me_fuel", "lcv_mj_kg", "wind_bf_rep", "wave_m_rep", "rob_mt"]


def read_cormorant(path):
    r = pd.read_csv(path, na_values=["", "-"])
    mgo = (r["ME MGO"].fillna(0) > 0) | (r.LCV >= 42.5)   # the export splits ME fuel by grade
    out = pd.DataFrame({
        "vessel": r.Vessel.str.title(),
        "report_utc": pd.to_datetime(r["Report Date (UTC)"], format="%d-%b-%Y %H:%M"),
        "report_type": r.Rpt.map(TYPES), "voyage_id": r.Voy, "condition": r.Cond.map(COND),
        "draft_fwd_m": r.Fwd, "draft_aft_m": r.Aft, "steaming_hours": r.Hrs,
        "distance_og_nm": r["Dist OG"], "speed_og_kn": r["Spd OG"], "speed_tw_kn": r["Spd TW"],
        "rpm": r.RPM, "shaft_power_kw": r["SHP kW"],
        "me_foc_mt": np.where(mgo, r["ME MGO"], r["ME VLSFO"]),
        "ae_foc_mt": r["AE t"], "blr_foc_mt": r["Blr t"],
        "me_fuel": np.where(mgo, "MGO", "VLSFO"),
        "lcv_mj_kg": r.LCV, "wind_bf_rep": r.BF, "wave_m_rep": r["Wave m"], "rob_mt": r.ROB})
    return out[COLS]


def _num(s):
    """'11.72 h' -> 11.72, '-' -> NaN."""
    return pd.to_numeric(s.astype(str).str.extract(r"(-?\d+(?:\.\d+)?)")[0], errors="coerce")


def read_fulmar(path):
    r = pd.read_csv(path, skiprows=2, dtype=str)          # two title lines above the header
    r = r[r.Date.str.fullmatch(r"\d{8}", na=False)]       # drop footers and blank lines
    fa = r["Draft F/A"].str.split("/", expand=True)
    me = r["ME fuel"].str.split(" ", n=1, expand=True)    # 'VLSFO 28.04'
    out = pd.DataFrame({
        "vessel": "Fulmar",
        "report_utc": pd.to_datetime(r.Date, format="%Y%m%d") + pd.Timedelta(hours=12),
        "report_type": r.Report.map(TYPES), "voyage_id": r.Voyage, "condition": r.Status.map(COND),
        "draft_fwd_m": _num(fa[0]), "draft_aft_m": _num(fa[1]), "steaming_hours": _num(r.Steaming),
        "distance_og_nm": _num(r.Distance), "speed_og_kn": _num(r.SOG), "speed_tw_kn": _num(r.STW),
        "rpm": _num(r.Revs), "shaft_power_kw": _num(r["Shaft power"]),
        "me_foc_mt": _num(me[1]), "ae_foc_mt": _num(r["AE fuel"]), "blr_foc_mt": _num(r.Boiler),
        "me_fuel": me[0], "lcv_mj_kg": _num(r["LCV MJ/kg"]), "wind_bf_rep": _num(r.Wind),
        "wave_m_rep": _num(r["Sea m"]), "rob_mt": _num(r.ROB)})
    return out[COLS]


def read_petrel(path):
    r = pd.read_csv(path, sep=";", decimal=",", na_values=["N/A", ""])
    local = pd.to_datetime(r.DATE_LOCALE, format="%d/%m/%Y %H:%M")
    out = pd.DataFrame({
        "vessel": r.NOM_NAVIRE,
        "report_utc": local - pd.to_timedelta(r.UTC_OFFSET_H, unit="h"),   # local = UTC + offset
        "report_type": r.TYPE, "voyage_id": r.VOYAGE, "condition": r.ETAT.map(COND),
        "draft_fwd_m": r.TE_AV, "draft_aft_m": r.TE_AR, "steaming_hours": r.HEURES,
        "distance_og_nm": r.DIST_FOND_NM, "speed_og_kn": r.VIT_FOND, "speed_tw_kn": r.VIT_EAU,
        "rpm": r.RPM, "shaft_power_kw": np.nan,                               # no torque meter
        "me_foc_mt": r.CONSO_PP_KG / 1000, "ae_foc_mt": r.CONSO_AUX_KG / 1000,
        "blr_foc_mt": r.CONSO_CHAUD_KG / 1000, "me_fuel": r.CARBURANT, "lcv_mj_kg": r.PCI,
        "wind_bf_rep": pd.to_numeric(r.VENT.str.replace("BF", "").str.strip()),
        "wave_m_rep": r.HOULE_M, "rob_mt": r.ROB_T})
    return out[COLS]


if __name__ == "__main__":
    import vpa_helpers as h
    d = "data/raw_exports/"
    raw = pd.concat([read_cormorant(d + "cormorant_vessel_portal.csv"), read_fulmar(d + "fulmar_agent_report.csv"),
                     read_petrel(d + "petrel_fleet_office.csv")], ignore_index=True)
    ref = h.load_noon()[COLS]
    key = ["vessel", "report_utc"]
    m = raw.drop_duplicates(key).merge(ref.drop_duplicates(key), on=key, suffixes=("", "_ref"))
    print("raw rows", len(raw), "matched", len(m), "of", len(ref))
    for c in COLS[2:]:
        a, b = m[c], m[c + "_ref"]
        if a.dtype.kind in "fi":
            bad = ~(np.isclose(a, b, atol=0.011) | (a.isna() & b.isna()))
        else:
            bad = a.astype(str) != b.astype(str)
        if bad.sum():
            print(c, int(bad.sum()), m.loc[bad, ["vessel", "report_utc", c, c + "_ref"]].head(2).to_dict("records"))
