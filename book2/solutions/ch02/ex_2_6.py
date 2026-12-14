"""Exercise 2.6: reported SFOC of MV Cormorant's laden noon reports against the truth file."""
import csv
from statistics import median

from shipcalc import sfoc

true_sfoc = {}
with open("data/truth/truth_daily.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] == "Cormorant" and row["sfoc_true"]:
            true_sfoc[row["date"]] = float(row["sfoc_true"])

ratios = []
with open("data/raw/noon_reports.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] != "Cormorant" or row["report_type"] != "NOON" or row["condition"] != "LADEN":
            continue
        if float(row["steaming_hours"]) < 23 or row["me_foc_mt"] == "" or float(row["shaft_power_kw"]) <= 0:
            continue
        value = sfoc(float(row["me_foc_mt"]), float(row["shaft_power_kw"]), float(row["steaming_hours"]),
                     float(row["lcv_mj_kg"]))
        ratios.append(value / true_sfoc[row["report_utc"][:10]])

print(f"{len(ratios)} reports; median ratio of reported to true SFOC {median(ratios):.3f}")
