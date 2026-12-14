import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])

is_fulmar = reports["vessel"] == "Fulmar"
is_2025 = reports["report_utc"].dt.year == 2025
fulmar = reports[is_fulmar & is_2025]

mean_all_reports = fulmar["me_foc_mt"].mean()

noon = fulmar[fulmar["report_type"] == "NOON"]
mean_noon_reports = noon["me_foc_mt"].mean()

at_sea = fulmar[fulmar["report_type"] != "PORT"]
days_at_sea = at_sea["steaming_hours"].sum() / 24
per_day_at_sea = at_sea["me_foc_mt"].sum() / days_at_sea

print(f"Reports for MV Fulmar in 2025:  {len(fulmar)}")
print(f"Mean of all reports:            {mean_all_reports:.1f} t")
print(f"Mean of noon reports:           {mean_noon_reports:.1f} t")
print(f"Consumption per day at sea:     {per_day_at_sea:.1f} t/day")
print(f"Days at sea:                    {days_at_sea:.1f}")
