import csv

empty = {}
reports = 0

with open("data/raw/noon_reports.csv", newline="") as f:
    for row in csv.DictReader(f):
        if row["vessel"] != "Cormorant" or row["report_type"] != "NOON":
            continue
        reports += 1
        for column, value in row.items():
            if value == "":
                empty[column] = empty.get(column, 0) + 1

print(f"Noon reports of MV Cormorant: {reports}")
for column, count in empty.items():
    print(f"{column:16s} {count:4d} empty")
