# Question: how many tonnes of fuel did MV Fulmar's main and auxiliary engines burn together
# per day at sea in 2025, with "at sea" meaning every report except port reports?
import pandas as pd

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
fulmar = reports[(reports["vessel"] == "Fulmar") & (reports["report_utc"].dt.year == 2025)]
at_sea = fulmar[fulmar["report_type"] != "PORT"]
days_at_sea = at_sea["steaming_hours"].sum() / 24

main = at_sea["me_foc_mt"].sum() / days_at_sea
auxiliary = at_sea["ae_foc_mt"].sum() / days_at_sea
print(f"Main engine:        {main:.1f} t/day")
print(f"Auxiliary engines:  {auxiliary:.1f} t/day")
print(f"Together:           {main + auxiliary:.1f} t/day over {days_at_sea:.1f} days at sea")
