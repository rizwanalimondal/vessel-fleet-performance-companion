import csv
from statistics import correlation, mean, median

from shipcalc import admiralty_coefficient, displacement, mean_draught

table = []
with open("data/raw/hydrostatics.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] == "Cormorant":
            table.append((float(row["mean_draft_m"]), float(row["displacement_t"])))

results = []
skipped = 0

with open("data/raw/noon_reports.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] != "Cormorant" or row["report_type"] != "NOON":
            continue
        if row["condition"] != "LADEN" or float(row["steaming_hours"]) < 23:
            continue
        if float(row["hc_wave_m"]) > 2.0 or float(row["hc_wind_kn"]) > 20:
            continue
        if row["speed_tw_kn"] == "" or float(row["shaft_power_kw"]) <= 0:
            skipped += 1
            continue

        draught = mean_draught(float(row["draft_fwd_m"]), float(row["draft_aft_m"]))
        coeff = admiralty_coefficient(displacement(draught, table),
                                      float(row["speed_tw_kn"]),
                                      float(row["shaft_power_kw"]))

        year, month = int(row["report_utc"][:4]), int(row["report_utc"][5:7])
        quarter = f"{year}Q{(month - 1) // 3 + 1}"
        results.append({"date": row["report_utc"][:10], "quarter": quarter,
                        "coefficient": coeff})

print(f"Reports used: {len(results)}; skipped for missing speed or power: {skipped}")

by_quarter = {}
for r in results:
    if r["quarter"] not in by_quarter:
        by_quarter[r["quarter"]] = []
    by_quarter[r["quarter"]].append(r["coefficient"])

# Check against the truth files (Section 2.11)
true_factor = {}
with open("data/truth/truth_daily.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] == "Cormorant":
            true_factor[row["date"]] = float(row["F"])

factor_by_quarter = {}
for r in results:
    if r["quarter"] not in factor_by_quarter:
        factor_by_quarter[r["quarter"]] = []
    factor_by_quarter[r["quarter"]].append(true_factor[r["date"]])

estimated, inverse_true = [], []
for q in by_quarter:
    c, f_true = median(by_quarter[q]), mean(factor_by_quarter[q])
    print(f"{q}  {len(by_quarter[q]):3d} reports  coefficient {c:6.1f}  true F {f_true:.3f}")
    estimated.append(c)
    inverse_true.append(1 / f_true)

print(f"Correlation with 1/F: {correlation(estimated, inverse_true):.2f}")
