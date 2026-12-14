import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv")

print("Rows:", len(reports))
print("Columns:", len(reports.columns))
print(reports["vessel"].value_counts())
