"""Exercise 1.3: the three values of Listing 1.2 for MV Cormorant in 2024, beside MV Fulmar in 2025."""
import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])

for vessel, year in [("Cormorant", 2024), ("Fulmar", 2025)]:
    ship = reports[(reports["vessel"] == vessel) & (reports["report_utc"].dt.year == year)]
    mean_all_reports = ship["me_foc_mt"].mean()
    mean_noon_reports = ship.loc[ship["report_type"] == "NOON", "me_foc_mt"].mean()
    at_sea = ship[ship["report_type"] != "PORT"]
    per_day_at_sea = at_sea["me_foc_mt"].sum() / (at_sea["steaming_hours"].sum() / 24)
    port_share = (ship["report_type"] == "PORT").mean()
    print(f"{vessel} {year}: all reports {mean_all_reports:.1f} t, noon reports {mean_noon_reports:.1f} t, "
          f"per day at sea {per_day_at_sea:.1f} t/day; ratio {mean_all_reports / per_day_at_sea:.2f}; "
          f"port reports {100 * port_share:.0f} per cent")
