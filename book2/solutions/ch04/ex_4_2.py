"""Exercise 4.2: the zone of each report's longitude against the offset the ship used."""
from common import latest_reports
from units import zone_offset

ship = latest_reports().query("vessel == 'Shearwater'").copy()
ship["zone"] = ship["lon"].map(zone_offset)
ship["difference"] = ship["utc_offset_h"] - ship["zone"]
print(ship["difference"].value_counts().sort_index())
ship["next_offset"] = ship["utc_offset_h"].shift(-1)
ship["previous_offset"] = ship["utc_offset_h"].shift(1)
odd = ship[ship["difference"] != 0]
changes = (odd["utc_offset_h"] != odd["next_offset"]) | (odd["utc_offset_h"] != odd["previous_offset"])
print(f"{len(odd)} reports differ; {changes.sum()} of them are on the day before or after a change of the ship's clocks")
print(odd[["report_utc", "lon", "utc_offset_h", "zone", "report_type"]].head(6).to_string(index=False))
