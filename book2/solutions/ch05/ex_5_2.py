"""Exercise 5.2: a third report in the office sample, 1 March at a zone of minus five hours."""
import pandas as pd

from parsers import read_office

office = read_office("solutions/ch05/files/office_sample.csv")
assert len(office) == 3
assert office.loc[2, "report_utc"] == pd.Timestamp("2023-03-01 15:00")
assert office.loc[2, "condition"] == "BALLAST"

month_first = pd.to_datetime("01/03/2023 10:00", format="%m/%d/%Y %H:%M")
print(f"read month first, 01/03/2023 is {month_first:%d %B %Y}, without any error")
try:
    pd.to_datetime("15/03/2023 14:00", format="%m/%d/%Y %H:%M")
except ValueError:
    print("read month first, 15/03/2023 raises ValueError")
print("All checks passed.")
