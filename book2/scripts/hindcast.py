import json
import numpy as np
import pandas as pd

with open("data/raw/fleet/hindcast/shearwater_hindcast.json") as file:
    feed = json.load(file)
print(feed["interval_h"], feed["conventions"]["wind"])

weather = pd.DataFrame(feed["records"])
weather["time_utc"] = pd.to_datetime(weather["time_utc"]).dt.tz_localize(None).dt.as_unit("us")
weather["wind_kn"] = np.hypot(weather["wind_u_ms"], weather["wind_v_ms"]) * 3600 / 1852
weather["wind_from_deg"] = np.degrees(np.arctan2(-weather["wind_u_ms"], -weather["wind_v_ms"])) % 360
columns = ["wind_u_ms", "wind_v_ms", "wind_kn", "wind_from_deg"]
print(weather.set_index("time_utc")[columns].head(3).round(1))

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv", parse_dates=["report_utc"])
reports = reports.sort_values(["report_id", "revision"])
reports = reports.drop_duplicates(subset="report_id", keep="last")
ship = reports[reports["vessel"] == "Shearwater"].sort_values("report_utc")

weather = pd.merge_asof(weather.sort_values("time_utc"), ship[["report_utc", "report_id"]],
                        left_on="time_utc", right_on="report_utc", direction="forward")
period = weather.groupby("report_id").agg(hc_records=("hs_m", "count"), hc_wave_m=("hs_m", "mean"),
                                          hc_wind_kn=("wind_kn", "mean"))
ship = ship.merge(period, on="report_id", how="left", validate="one_to_one")

days = ship[(ship["report_type"] == "NOON") & (ship["steaming_hours"] >= 23)]
print(days["hc_records"].value_counts().sort_index())
print(days[["wave_m_rep", "hc_wave_m"]].corr().round(2))
