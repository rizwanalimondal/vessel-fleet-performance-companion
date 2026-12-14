import json
import pandas as pd

from units import imo_valid

ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv", dtype={"imo_fictional": "str"})
ships["imo_ok"] = ships["imo_fictional"].map(imo_valid)
print(ships[["prefix", "vessel", "imo_fictional", "imo_ok"]].head(3))

with open("data/raw/fleet/hindcast/shearwater_hindcast.json") as file:
    feed = json.load(file)
print(feed["vessel"], repr(feed["imo"]))
print(ships.loc[ships["imo_fictional"] == feed["imo"], "vessel"].tolist())
