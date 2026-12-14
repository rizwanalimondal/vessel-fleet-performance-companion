"""Exercise 8.1: a straight line through each period between maintenance events."""
import numpy as np
import pandas as pd

from common import ship_days

days = ship_days("Shearwater")
calm = days[~days["excluded"] & (days["condition"] == "LADEN") & (days["wave_m_rep"] <= 2)]
for period, group in calm.groupby("period"):
    years = (group["report_utc"] - group["report_utc"].min()).dt.days / 365.25
    slope, intercept = np.polyfit(years, group["admiralty"], 1)
    print(f"period {period}: {len(group)} days from {group['report_utc'].min():%Y-%m-%d}, "
          f"slope {slope:+.1f} per year, {slope / intercept * 100:+.1f} per cent of the start per year")

# the same fit to 1 / F from the truth file, the change that the hull alone would cause
truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "F"]]
calm = calm.merge(truth, on="report_id", validate="one_to_one")
for period, group in calm.groupby("period"):
    years = (group["report_utc"] - group["report_utc"].min()).dt.days / 365.25
    slope, intercept = np.polyfit(years, 1 / group["F"], 1)
    print(f"period {period}: true hull {slope / intercept * 100:+.1f} per cent per year")
