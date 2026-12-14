"""Exercise 8.5: the comparison of Listing 8.8 for MT Albatross's dry docking of April 2025."""
import pandas as pd

from common import maintenance, ship_days

days = ship_days("Albatross")
calm = days[~days["excluded"] & (days["condition"] == "LADEN") & (days["wave_m_rep"] <= 2)]
events = maintenance("Albatross")
truth = pd.read_csv("data/truth/fleet/events.csv", parse_dates=["time_utc"])
truth = truth[truth["vessel"] == "Albatross"]
print(truth[["time_utc", "event", "disclosed", "F_before", "F_after"]].to_string(index=False))

for _, event in events.iterrows():
    gap = (calm["report_utc"] - event["event_date"]).dt.days
    for window in [60, 120]:
        before = calm.loc[gap.between(-window, -1), "admiralty"]
        after = calm.loc[gap.between(1, window), "admiralty"]
        print(f"{event['event_type']} {event['event_date']:%Y-%m-%d}, {window} days: "
              f"{before.median():.1f} before ({len(before)} days), {after.median():.1f} after "
              f"({len(after)} days), {(after.median() / before.median() - 1) * 100:+.1f} per cent")
dock = truth[truth["event"] == "DRYDOCK_RECOAT"].iloc[0]
print(f"hull alone: F {dock['F_before']} to {dock['F_after']}, "
      f"{(dock['F_before'] / dock['F_after'] - 1) * 100:+.1f} per cent on the Admiralty coefficient")
print(f"hull and propeller repair together: {(dock['F_before'] * 1.04 / dock['F_after'] - 1) * 100:+.1f} per cent")

# the Admiralty coefficient by period, as measured and with the true hull and propeller factors removed
edges = pd.to_datetime(["2023-01-01", "2024-11-07", "2025-04-19", "2026-07-01"])
calm = calm.assign(window=pd.cut(calm["report_utc"], edges, right=False))
truth_days = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "F", "propeller_factor"]]
calm = calm.merge(truth_days, on="report_id", validate="one_to_one")
calm["hull_removed"] = calm["admiralty"] * calm["F"]
calm["both_removed"] = calm["hull_removed"] * calm["propeller_factor"]
print(calm.groupby("window", observed=True)[["admiralty", "hull_removed", "both_removed"]].median().round(1).to_string())
