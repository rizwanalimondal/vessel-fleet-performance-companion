"""Exercise 8.6: Listing 8.7 rewritten with plots.period_medians."""
import plots
from common import maintenance, ship_days

days = ship_days("Shearwater")
days = days[~days["excluded"]]
events = maintenance("Shearwater")
events = events.assign(label=events["event_type"].map({"UW_HULL_CLEAN": "Hull cleaning",
                                                       "DRYDOCK_RECOAT": "Dry dock"}))
plots.use_style()
fig, (top, bottom) = plots.figure(rows=2, height_in=2.2)

top.plot(days["report_utc"], days["fuel_t_day"], linestyle="none", marker="o",
         markersize=2, color="0.72")
rolling = days.set_index("report_utc")["fuel_t_day"].rolling("30D").median()
top.plot(rolling.index, rolling, color="black")
top.set_ylabel("ME fuel (t/day)")

calm = days[(days["condition"] == "LADEN") & (days["wave_m_rep"] <= 2)]
bottom.plot(calm["report_utc"], calm["admiralty"], linestyle="none", marker="o",
            markersize=2, color="0.72")
plots.period_medians(bottom, calm, "admiralty", "period")
bottom.set_ylabel("Admiralty coefficient")

for ax in (top, bottom):
    plots.mark_events(ax, events, label_column="label")
plots.save(fig, "ex_8_6_shearwater")
print(calm.groupby("period")["admiralty"].median().round(1).to_string())
