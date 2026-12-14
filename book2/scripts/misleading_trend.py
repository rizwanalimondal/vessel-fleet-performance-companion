import duckdb
import matplotlib.pyplot as plt
import numpy as np

con = duckdb.connect("data/fleet.duckdb", read_only=True)
days = con.sql("""
    SELECT report_utc, me_foc_mt / steaming_hours * 24 AS fuel_t_day
    FROM reports
    WHERE vessel = 'Shearwater' AND report_type = 'NOON' AND steaming_hours >= 23
      AND me_foc_mt IS NOT NULL
    ORDER BY report_utc
""").df()

years = (days["report_utc"] - days["report_utc"].min()).dt.days / 365.25
slope, intercept = np.polyfit(years, days["fuel_t_day"], 1)
print(f"{len(days)} days, trend {slope:.2f} t/day per year, "
      f"{slope / days['fuel_t_day'].mean() * 100:.1f} per cent of the mean per year")

fig, ax = plt.subplots(figsize=(6, 3))
ax.scatter(days["report_utc"], days["fuel_t_day"], s=6, color="tab:blue")
ax.plot(days["report_utc"], intercept + slope * years, color="tab:red")
ax.set_ylabel("ME fuel (t/day)")
fig.savefig("results/shearwater_trendline.png", dpi=150)
