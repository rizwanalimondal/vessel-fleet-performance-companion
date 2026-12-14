"""Quarterly Admiralty coefficient and apparent slip of MV Cormorant, laden, for a chosen wave limit (Exercises 2.4, 2.5)."""
import csv
from statistics import correlation, mean, median

from shipcalc import admiralty_coefficient, apparent_slip, displacement, mean_draught

PITCH_M = 5.95


def quarterly(max_wave_m=2.0):
    table = []
    with open("data/raw/hydrostatics.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["vessel"] == "Cormorant":
                table.append((float(row["mean_draft_m"]), float(row["displacement_t"])))
    true_factor = {}
    with open("data/truth/truth_daily.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["vessel"] == "Cormorant":
                true_factor[row["date"]] = float(row["F"])

    by_quarter = {}
    with open("data/raw/noon_reports.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["vessel"] != "Cormorant" or row["report_type"] != "NOON":
                continue
            if row["condition"] != "LADEN" or float(row["steaming_hours"]) < 23:
                continue
            if float(row["hc_wave_m"]) > max_wave_m or float(row["hc_wind_kn"]) > 20:
                continue
            if row["speed_tw_kn"] == "" or float(row["shaft_power_kw"]) <= 0:
                continue
            draught = mean_draught(float(row["draft_fwd_m"]), float(row["draft_aft_m"]))
            speed = float(row["speed_tw_kn"])
            year, month = int(row["report_utc"][:4]), int(row["report_utc"][5:7])
            quarter = f"{year}Q{(month - 1) // 3 + 1}"
            by_quarter.setdefault(quarter, []).append({
                "coefficient": admiralty_coefficient(displacement(draught, table), speed,
                                                     float(row["shaft_power_kw"])),
                "slip": apparent_slip(speed, float(row["rpm"]), PITCH_M) if row["rpm"] else None,
                "F": true_factor[row["report_utc"][:10]]})
    return by_quarter


def summary(by_quarter):
    rows = []
    for q, reports in by_quarter.items():
        rows.append((q, len(reports), median(r["coefficient"] for r in reports),
                     median(r["slip"] for r in reports if r["slip"] is not None),
                     mean(r["F"] for r in reports)))
    return rows


if __name__ == "__main__":
    rows = summary(quarterly())
    for q, n, c, s, f in rows:
        print(f"{q}  {n:3d} reports  coefficient {c:6.1f}  slip {s:6.1%}  true F {f:.3f}")
    print(f"Correlation of coefficient and slip: {correlation([r[2] for r in rows], [r[3] for r in rows]):.2f}")
