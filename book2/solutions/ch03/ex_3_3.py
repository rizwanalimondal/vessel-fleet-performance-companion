"""Exercise 3.3: reports with no main engine consumption, by ship and year."""
import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
missing = reports["me_foc_mt"].isna()
print(missing.groupby([reports["vessel"], reports["report_utc"].dt.year]).sum().unstack(fill_value=0))
