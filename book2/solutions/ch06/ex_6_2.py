"""Exercise 6.2: condition_vs_draught applied to every ship type, and MV Kittiwake's draughts."""
import numpy as np

from common import injected, prepared
from plots import figure, save, use_style
from quality import sea_day

table = prepared()
by_ship = table.groupby("vessel")["mean_draught_m"]
middle = (by_ship.transform(lambda d: d.quantile(0.05)) + by_ship.transform(lambda d: d.quantile(0.95))) / 2
expected = np.where(table["mean_draught_m"] > middle, "LADEN", "BALLAST")
hit = sea_day(table) & (table["condition"] != expected)
innocent = table[hit & ~table["report_id"].isin(injected()["report_id"])]
print(innocent.groupby("vessel").size().to_string())
print(len(innocent[innocent["vessel"].isin(["Kittiwake", "Guillemot"])]), "correct reports of the container ships")

kittiwake = table[sea_day(table) & (table["vessel"] == "Kittiwake")]
use_style()
fig, (ax,) = figure(height_in=2.6)
ax.hist(kittiwake["mean_draught_m"], bins=40, color="0.5")
ax.axvline(middle[kittiwake.index].iloc[0], color="black", linewidth=1)
ax.set_xlabel("Mean draught on sea days (m)")
ax.set_ylabel("Reports")
save(fig, "ex_6_2_kittiwake_draught")
print(kittiwake.groupby("condition")["mean_draught_m"].describe().round(2).to_string())
