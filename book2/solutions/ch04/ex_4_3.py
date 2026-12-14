"""Exercise 4.3: 23- and 25-hour days at sea, by ship and year."""
from common import latest_reports

reports = latest_reports()
reports["interval_h"] = reports.groupby("vessel")["report_utc"].diff().dt.total_seconds() / 3600
reports["previous_type"] = reports.groupby("vessel")["report_type"].shift(1)
days = reports[(reports["report_type"] == "NOON") & (reports["previous_type"] == "NOON")]
odd = days[days["interval_h"].isin([23, 25])]
print(odd.groupby(["vessel", odd["report_utc"].dt.year]).size().unstack(fill_value=0))
print(reports.groupby("vessel")["lon"].agg(lambda x: round(x.max() - x.min())).rename("longitude range"))
