"""Readers for the raw noon-report exports of the companion fleet (Chapter 5)."""
import numpy as np
import pandas as pd

COLUMNS = ["vessel", "report_utc", "report_type", "voyage_id", "condition",
           "draft_fwd_m", "draft_aft_m", "steaming_hours", "distance_og_nm",
           "speed_og_kn", "speed_tw_kn", "rpm", "shaft_power_kw", "me_foc_mt",
           "ae_foc_mt", "blr_foc_mt", "me_fuel", "lcv_mj_kg", "wind_bf_rep",
           "wave_m_rep", "rob_mt"]
TEXT = ["vessel", "report_type", "voyage_id", "condition", "me_fuel"]
REPORT_TYPES = {"NOON", "DEPARTURE", "ARRIVAL", "PORT"}
CONDITIONS = {"LADEN", "BALLAST"}


def check_layout(table):
    """Stop with a message if a table does not have the common layout."""
    if list(table.columns) != COLUMNS:
        raise ValueError(f"columns differ from the common layout: {list(table.columns)}")
    if not pd.api.types.is_datetime64_any_dtype(table["report_utc"]):
        raise ValueError("report_utc is not a time")
    for column in COLUMNS:
        if column not in TEXT + ["report_utc"] and not pd.api.types.is_numeric_dtype(table[column]):
            raise ValueError(f"{column} is not numeric")
    unknown = set(table["report_type"].dropna()) - REPORT_TYPES
    unknown |= set(table["condition"].dropna()) - CONDITIONS
    if unknown:
        raise ValueError(f"unknown codes: {sorted(unknown)}")
    return table


def read_portal(path):
    """Vessel portal export: one column per grade of main engine fuel."""
    raw = pd.read_csv(path, na_values=["", "-"])
    mgo = (raw["ME MGO"] > 0) | (raw["LCV"] >= 42.5)
    table = pd.DataFrame({
        "vessel": raw["Vessel"].str.title(),
        "report_utc": pd.to_datetime(raw["Report Date (UTC)"], format="%d-%b-%Y %H:%M"),
        "report_type": raw["Rpt"].map({"N": "NOON", "D": "DEPARTURE", "A": "ARRIVAL", "P": "PORT"}),
        "voyage_id": raw["Voy"],
        "condition": raw["Cond"].map({"L": "LADEN", "B": "BALLAST"}),
        "draft_fwd_m": raw["Fwd"], "draft_aft_m": raw["Aft"],
        "steaming_hours": raw["Hrs"], "distance_og_nm": raw["Dist OG"],
        "speed_og_kn": raw["Spd OG"], "speed_tw_kn": raw["Spd TW"],
        "rpm": raw["RPM"], "shaft_power_kw": raw["SHP kW"],
        "me_foc_mt": raw["ME MGO"].where(mgo, raw["ME VLSFO"]),
        "ae_foc_mt": raw["AE t"], "blr_foc_mt": raw["Blr t"],
        "me_fuel": np.where(mgo, "MGO", "VLSFO"),
        "lcv_mj_kg": raw["LCV"], "wind_bf_rep": raw["BF"],
        "wave_m_rep": raw["Wave m"], "rob_mt": raw["ROB"]})
    return check_layout(table)


NUMBER = r"(-?\d+(?:\.\d+)?)"


def number(column):
    """The first number in each text value: '11.72 h' gives 11.72, '-' gives NaN."""
    return pd.to_numeric(column.str.extract(NUMBER)[0])


def read_agent(path):
    """Agent's daily report: title lines above the headings, units inside the values."""
    raw = pd.read_csv(path, skiprows=2, dtype=str)
    raw = raw[raw["Date"].str.fullmatch(r"\d{8}", na=False)]
    draft = raw["Draft F/A"].str.split("/", expand=True)
    fuel = raw["ME fuel"].str.split(" ", n=1, expand=True)
    table = pd.DataFrame({
        "vessel": "Fulmar",
        "report_utc": pd.to_datetime(raw["Date"], format="%Y%m%d") + pd.Timedelta(hours=12),
        "report_type": raw["Report"].map({"NOON REPORT": "NOON", "DEPARTURE NOTICE": "DEPARTURE",
                                          "ARRIVAL NOTICE": "ARRIVAL", "IN PORT": "PORT"}),
        "voyage_id": raw["Voyage"],
        "condition": raw["Status"].str.upper(),
        "draft_fwd_m": number(draft[0]), "draft_aft_m": number(draft[1]),
        "steaming_hours": number(raw["Steaming"]), "distance_og_nm": number(raw["Distance"]),
        "speed_og_kn": number(raw["SOG"]), "speed_tw_kn": number(raw["STW"]),
        "rpm": number(raw["Revs"]), "shaft_power_kw": number(raw["Shaft power"]),
        "me_foc_mt": number(fuel[1]), "ae_foc_mt": number(raw["AE fuel"]),
        "blr_foc_mt": number(raw["Boiler"]), "me_fuel": fuel[0],
        "lcv_mj_kg": number(raw["LCV MJ/kg"]), "wind_bf_rep": number(raw["Wind"]),
        "wave_m_rep": number(raw["Sea m"]), "rob_mt": number(raw["ROB"])})
    return check_layout(table)


def read_office(path):
    """French fleet office export: semicolons, decimal commas, local time, kilograms."""
    raw = pd.read_csv(path, sep=";", decimal=",", na_values=["N/A", ""])
    local = pd.to_datetime(raw["DATE_LOCALE"], format="%d/%m/%Y %H:%M")
    table = pd.DataFrame({
        "vessel": raw["NOM_NAVIRE"],
        "report_utc": local - pd.to_timedelta(raw["UTC_OFFSET_H"], unit="h"),
        "report_type": raw["TYPE"], "voyage_id": raw["VOYAGE"],
        "condition": raw["ETAT"].map({"CHARGE": "LADEN", "LEGE": "BALLAST"}),
        "draft_fwd_m": raw["TE_AV"], "draft_aft_m": raw["TE_AR"],
        "steaming_hours": raw["HEURES"], "distance_og_nm": raw["DIST_FOND_NM"],
        "speed_og_kn": raw["VIT_FOND"], "speed_tw_kn": raw["VIT_EAU"],
        "rpm": raw["RPM"], "shaft_power_kw": np.nan,
        "me_foc_mt": raw["CONSO_PP_KG"] / 1000, "ae_foc_mt": raw["CONSO_AUX_KG"] / 1000,
        "blr_foc_mt": raw["CONSO_CHAUD_KG"] / 1000, "me_fuel": raw["CARBURANT"],
        "lcv_mj_kg": raw["PCI"], "wind_bf_rep": number(raw["VENT"]),
        "wave_m_rep": raw["HOULE_M"], "rob_mt": raw["ROB_T"]})
    return check_layout(table)
