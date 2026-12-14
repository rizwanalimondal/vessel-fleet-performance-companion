"""Exercise 2.2: admiralty_cormorant.py with a counter for each of the four categories set aside."""
import csv

from shipcalc import admiralty_coefficient, displacement, mean_draught

table = []
with open("data/raw/hydrostatics.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] == "Cormorant":
            table.append((float(row["mean_draft_m"]), float(row["displacement_t"])))

used = other_ship_or_type = not_laden_or_short = weather = missing = 0
with open("data/raw/noon_reports.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] != "Cormorant" or row["report_type"] != "NOON":
            other_ship_or_type += 1
            continue
        if row["condition"] != "LADEN" or float(row["steaming_hours"]) < 23:
            not_laden_or_short += 1
            continue
        if float(row["hc_wave_m"]) > 2.0 or float(row["hc_wind_kn"]) > 20:
            weather += 1
            continue
        if row["speed_tw_kn"] == "" or float(row["shaft_power_kw"]) <= 0:
            missing += 1
            continue
        draught = mean_draught(float(row["draft_fwd_m"]), float(row["draft_aft_m"]))
        admiralty_coefficient(displacement(draught, table), float(row["speed_tw_kn"]), float(row["shaft_power_kw"]))
        used += 1

print(f"Other ship or report type: {other_ship_or_type}")
print(f"Ballast or under 23 hours: {not_laden_or_short}")
print(f"Waves over 2 m or wind over 20 kn: {weather}")
print(f"Missing speed or power: {missing}")
print(f"Used: {used}; total {other_ship_or_type + not_laden_or_short + weather + missing + used}")
