"""Exercise 3.4: the gap on days without bunkering, per ship, 2023 to 2026."""
from balance import balance

days = balance().dropna(subset=["gap_mt"])
ordinary = days[days["bunkered_mt"] == 0]
small = ordinary[ordinary["gap_mt"].abs() <= 5]          # Book 1 also leaves out gaps over 5 t
for name, table in [("all days without bunkering", ordinary), ("and gaps of 5 t or less", small)]:
    share = 100 * table.groupby("vessel")["gap_mt"].sum() / table.groupby("vessel")["consumed_mt"].sum()
    print(name, share.round(2).to_dict())
