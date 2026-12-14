import pandas as pd

for local in ["2026-03-28 14:00", "2026-03-29 14:00"]:
    at_berth = pd.Timestamp(local).tz_localize("Europe/Amsterdam")
    print(at_berth, "->", at_berth.tz_convert("UTC"))

pd.Timestamp("2026-03-29 02:30").tz_localize("Europe/Amsterdam")
