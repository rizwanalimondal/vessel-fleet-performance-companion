"""Build the operations department's voyage log for MV Shearwater (Chapter 7 case; not a listing)."""
import sys
import pandas as pd

raw, out = sys.argv[1], sys.argv[2]
r = pd.read_csv(f"{raw}/fleet/noon_reports_fleet.csv", parse_dates=["report_utc", "received_utc"])
r = r.sort_values(["report_id", "revision", "received_utc"]).drop_duplicates("report_id", keep="last")
s = r[r.vessel == "Shearwater"].sort_values("report_utc")
rows, leg = [], []
for _, x in s.iterrows():
    row = {"date": x.report_utc.strftime("%Y-%m-%d"), "voyage": x.voyage_id, "entry": x.report_type,
           "from_port": x.from_port, "to_port": x.to_port,
           "distance_nm": x.distance_og_nm, "me_fuel_t": x.me_foc_mt, "ae_fuel_t": x.ae_foc_mt}
    rows.append(row)
    if x.report_type == "DEPARTURE":
        leg = []
    leg.append(row)
    if x.report_type == "ARRIVAL" and leg:
        rows.append({"date": row["date"], "voyage": x.voyage_id, "entry": "PASSAGE TOTAL",
                     "from_port": x.from_port, "to_port": x.to_port,
                     "distance_nm": round(sum(v["distance_nm"] for v in leg), 1),
                     "me_fuel_t": round(sum(v["me_fuel_t"] for v in leg if pd.notna(v["me_fuel_t"])), 2),
                     "ae_fuel_t": round(sum(v["ae_fuel_t"] for v in leg), 2)})
pd.DataFrame(rows).to_csv(out, index=False)
print(len(rows))
