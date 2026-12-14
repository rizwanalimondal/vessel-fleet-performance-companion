import duckdb

import plots

con = duckdb.connect("data/fleet.duckdb", read_only=True)
draughts = con.sql("""
    SELECT vessel, condition, (draft_fwd_m + draft_aft_m) / 2 AS mean_draught_m
    FROM reports
    WHERE report_type = 'NOON' AND vessel IN ('Shearwater', 'Kittiwake')
""").df()

plots.use_style()
fig, axes = plots.figure(rows=2, height_in=1.9, sharex=False)
for ax, vessel in zip(axes, ["Shearwater", "Kittiwake"]):
    ship = draughts[draughts["vessel"] == vessel]
    for condition, grey in [("BALLAST", "0.72"), ("LADEN", "0.3")]:
        values = ship.loc[ship["condition"] == condition, "mean_draught_m"]
        ax.hist(values, bins=40, range=(5, 15), color=grey, label=condition.lower())
    ax.set_title(f"{vessel}: mean draught on sea days", loc="left")
    ax.set_ylabel("Days")
    ax.legend(frameon=False)
axes[-1].set_xlabel("Mean draught (m)")
plots.save(fig, "fig_8_2_draughts")

print(draughts.groupby(["vessel", "condition"])["mean_draught_m"].describe()[["count", "min", "50%", "max"]].round(2))
