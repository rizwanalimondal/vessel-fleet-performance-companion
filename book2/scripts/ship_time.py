import pandas as pd

reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                      parse_dates=["report_utc", "report_smt", "received_utc"])
ship = reports[reports["vessel"] == "Shearwater"]

offset = pd.to_timedelta(ship["utc_offset_h"], unit="h")
utc = ship["report_smt"] - offset
print((utc == ship["report_utc"]).all())

columns = ["report_type", "report_smt", "utc_offset_h", "report_utc", "lon"]
print(ship[columns].iloc[24:28])
