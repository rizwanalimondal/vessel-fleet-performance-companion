"""Exercise 5.5: MT Albatross's JSON export read with json_normalize and compared with the harmonised file."""
import json

import numpy as np
import pandas as pd

with open("data/raw/fleet/raw/albatross_platform_export.json") as file:
    export = json.load(file)
for row, record in enumerate(export["reports"]):
    record["row"] = row                               # duplicated reports share identifier and revision
flat = pd.json_normalize(export["reports"])          # nested fields become columns such as navigation.sog_kn

# consumption is a list of one entry per consumer: one column of mass and one of grade for each
consumption = pd.json_normalize(export["reports"], record_path="consumption", meta=["row"])
wide = consumption.pivot(index="row", columns="consumer", values=["mt", "fuel"])
wide.columns = [f"{consumer}_{what}" for what, consumer in wide.columns]
flat = flat.merge(wide.reset_index(), on="row", how="left", validate="one_to_one")

utc = lambda column: pd.to_datetime(column).dt.tz_localize(None).dt.as_unit("us")
table = pd.DataFrame({
    "report_id": flat["id"], "revision": flat["revision"], "received_utc": utc(flat["received"]),
    "vessel": export["vessel"]["name"].split(" ", 1)[1].title(), "report_type": flat["type"],
    "report_utc": utc(flat["time.utc"]), "report_smt": pd.to_datetime(flat["time.smt"]),
    "utc_offset_h": flat["time.utc_offset_h"], "voyage_id": flat["voyage.id"],
    "from_port": flat["voyage.from_port"], "to_port": flat["voyage.to_port"],
    "condition": flat["voyage.condition"], "lat": flat["position.lat"], "lon": flat["position.lon"],
    "course_deg": flat["position.course_deg"], "draft_fwd_m": flat["draught.fwd_m"],
    "draft_aft_m": flat["draught.aft_m"], "cargo_mt": flat["voyage.cargo_mt"],
    "steaming_hours": flat["navigation.steaming_h"], "distance_og_nm": flat["navigation.distance_og_nm"],
    "distance_tw_nm": flat["navigation.distance_log_nm"], "speed_og_kn": flat["navigation.sog_kn"],
    "speed_tw_kn": flat["navigation.log_speed_kn"], "rpm": flat["engine.rpm"],
    "shaft_power_kw": flat["engine.shaft_power_kw"], "me_foc_mt": flat["ME_mt"], "ae_foc_mt": flat["AE_mt"],
    "blr_foc_mt": flat["BOILER_mt"], "me_fuel": flat["ME_fuel"], "ae_fuel": flat["AE_fuel"],
    "lcv_mj_kg": flat["fuel.lcv_mj_kg"], "wind_bf_rep": flat["weather.beaufort"],
    "wind_kn_rep": flat["weather.wind_kn"], "wind_rel_dir_deg": flat["weather.wind_rel_deg"],
    "wave_m_rep": flat["weather.sea_m"], "sea_temp_c": flat["weather.sea_temp_c"],
    "water_depth_m": flat["weather.depth_m"], "rob_mt": flat["fuel.rob_mt"], "remarks": flat["remarks"]})
print(len(table), "reports;", len(flat.columns), "columns after json_normalize")

harmonised = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                         parse_dates=["report_utc", "report_smt", "received_utc"])
harmonised = harmonised[harmonised["vessel"] == "Albatross"]
key = ["report_id", "revision", "received_utc"]   # a duplicate keeps its identifier and revision
pairs = table.merge(harmonised, on=key, suffixes=("", "_ref"), validate="one_to_one")
print(len(pairs), "matched of", len(harmonised), "in the harmonised file")
for column in harmonised.columns.drop(key + ["eu_scope_pct"]):
    mine, theirs = pairs[column], pairs[column + "_ref"]
    if pd.api.types.is_numeric_dtype(theirs) and pd.api.types.is_numeric_dtype(mine):
        same = np.isclose(mine, theirs, atol=0.005) | (mine.isna() & theirs.isna())
    else:
        same = (mine == theirs) | (mine.isna() & theirs.isna())
    if not same.all():
        print(f"{column}: {(~same).sum()} differences, e.g. {mine[~same].iloc[0]!r} against {theirs[~same].iloc[0]!r}")
print("comparison finished")
