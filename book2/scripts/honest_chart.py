import duckdb
import numpy as np
import pandas as pd

import plots

con = duckdb.connect("data/fleet.duckdb", read_only=True)
days = con.sql("""
    SELECT r.report_id, r.report_utc, r.condition, r.wave_m_rep, r.shaft_power_kw,
           r.distance_tw_nm / r.steaming_hours AS stw_kn,
           (r.draft_fwd_m + r.draft_aft_m) / 2 AS draught_m,
           r.me_foc_mt / r.steaming_hours * 24 AS fuel_t_day
    FROM reports AS r
    WHERE r.vessel = 'Shearwater' AND r.report_type = 'NOON' AND r.steaming_hours >= 23
      AND NOT EXISTS (SELECT 1 FROM flags AS f
                      WHERE f.report_id = r.report_id AND f.action = 'exclude')
    ORDER BY r.report_utc
""").df()
hydro = pd.read_csv("data/raw/fleet/hydrostatics_fleet.csv").query("vessel == 'Shearwater'")
events = pd.read_csv("data/raw/fleet/maintenance_log_fleet.csv", parse_dates=["event_date"])
events = events[(events["vessel"] == "Shearwater") & (events["event_type"] != "UW_INSPECTION")]
events = events.assign(label=events["event_type"].map({"UW_HULL_CLEAN": "Hull cleaning",
                                                       "DRYDOCK_RECOAT": "Dry dock"}))

displacement = np.interp(days["draught_m"], hydro["mean_draft_m"], hydro["displacement_t"])
days["admiralty"] = displacement ** (2 / 3) * days["stw_kn"] ** 3 / days["shaft_power_kw"]
days["period"] = np.searchsorted(events["event_date"].to_numpy(), days["report_utc"].to_numpy())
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
for _, period in calm.groupby("period"):
    level = period["admiralty"].median()
    bottom.plot([period["report_utc"].min(), period["report_utc"].max()], [level, level],
                color="black", linewidth=1.5)
bottom.set_ylabel("Admiralty coefficient")

for ax in (top, bottom):
    plots.mark_events(ax, events, label_column="label")
plots.save(fig, "fig_8_3_shearwater")
truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "F"]]
calm = calm.merge(truth, on="report_id", validate="one_to_one")
summary = calm.groupby("period").agg(start=("report_utc", "min"), days=("admiralty", "size"),
                                     admiralty=("admiralty", "median"), true_F=("F", "mean"))
print(summary.round({"admiralty": 1, "true_F": 3}))

for _, event in events.iterrows():
    gap = (calm["report_utc"] - event["event_date"]).dt.days
    before = calm.loc[gap.between(-60, -1), "admiralty"].median()
    after = calm.loc[gap.between(1, 60), "admiralty"].median()
    print(f"{event['label']:14} {event['event_date']:%Y-%m-%d}: {before:.1f} before, "
          f"{after:.1f} after, {(after / before - 1) * 100:+.1f} per cent")
