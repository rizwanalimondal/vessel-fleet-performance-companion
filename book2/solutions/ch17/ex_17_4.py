"""Exercise 17.4: calm days limited to 10 knots of head wind, the report tables rebuilt and scored."""
import contextlib
import io
import runpy

import pandas as pd

import hull_monthly

MAX_HEAD_WIND_KN = 10.0
original = hull_monthly.calm_sea_days


def calm_and_light_wind(vessel, max_wave_m=2.0):
    days = original(vessel, max_wave_m)
    return days[days["wind_head_kn"] <= MAX_HEAD_WIND_KN].copy()


def rebuild_and_score(calm_days):
    """report_tables.py and check_report.py run with the given calm-day function."""
    hull_monthly.calm_sea_days = calm_days            # both scripts import it from hull_monthly
    with contextlib.redirect_stdout(io.StringIO()):
        runpy.run_path("scripts/report_tables.py", run_name="__main__")
    scored = io.StringIO()
    with contextlib.redirect_stdout(scored):
        runpy.run_path("scripts/check_report.py", run_name="__main__")
    hull_monthly.calm_sea_days = original
    return pd.read_csv("results/report/status.csv").set_index("vessel"), scored.getvalue()


before, score_before = rebuild_and_score(original)
after, score_after = rebuild_and_score(calm_and_light_wind)
for vessel in before.index:
    kind = [("increasing" if "increasing" in s else "decreasing" if "decreasing" in s else
             "too few" if "too few" in s else "none detectable") for s in
            (before.loc[vessel, "status"], after.loc[vessel, "status"])]
    print(f"{vessel:10} {kind[0]:16} -> {kind[1]:16} days {before.loc[vessel, 'days_since_event']:.0f} -> "
          f"{after.loc[vessel, 'days_since_event']:.0f}")
print("scored with the filter of Chapter 16:\n" + score_before)
print("scored with the head-wind limit:\n" + score_after)
rebuild_and_score(original)                           # leave the tables as Chapter 17 made them
