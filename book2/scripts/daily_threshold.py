import pandas as pd

from monitor import hull_statistic

ships = ["Albatross", "Gannet", "Guillemot", "Kittiwake", "Puffin", "Shearwater", "Skua", "Tern"]
counts = {}
for vessel in ships:
    series = hull_statistic(vessel)
    in_2024 = series["time"].dt.year == 2024
    alarms = series[in_2024 & (series["z"] < -2)]
    counts[vessel] = len(alarms)
    if vessel == "Puffin":
        fault = alarms["time"].between("2024-06-10", "2024-09-25")
        print("Puffin:", len(alarms), "alarms in 2024,", int(fault.sum()), "during the fuel valve fault")
print(counts, "total", sum(counts.values()))
