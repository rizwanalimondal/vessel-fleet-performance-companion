"""A step in MV Razorbill's laden speed loss that no logged event explains: where it lies and how large it is."""
import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm

from hull_monthly import calm_sea_days

days = calm_sea_days("Razorbill")
laden = days[days["condition"] == "LADEN"].reset_index(drop=True)
months = (laden["report_utc"] - laden["report_utc"].iloc[0]).dt.days.to_numpy() / 30.44


def fit(split):
    """Speed loss as a straight line in time with a step between days split - 1 and split."""
    step = (np.arange(len(laden)) >= split).astype(float)
    return sm.OLS(laden["speed_loss_pct"].to_numpy(), sm.add_constant(np.column_stack([months, step])))


scan = pd.DataFrame({"split": range(15, len(laden) - 15)})
scan["ssr"] = [fit(split).fit().ssr for split in scan["split"]]
scan["before"] = laden["report_utc"].iloc[scan["split"] - 1].to_numpy()
scan["after"] = laden["report_utc"].iloc[scan["split"]].to_numpy()
best = scan.loc[scan["ssr"].idxmin()]
close = scan[scan["ssr"] <= 1.02 * best["ssr"]]
print(f"{len(laden)} laden calm days; best split between {best['before']:%d %b %Y} "
      f"and {best['after']:%d %b %Y}")
print(f"within 2 per cent of the best fit: splits from {close['before'].min():%d %b %Y} "
      f"to {close['after'].max():%d %b %Y}")

result = fit(int(best["split"])).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
print(f"step {result.params[2]:+.2f} points (standard error {result.bse[2]:.2f}); "
      f"trend {result.params[1]:+.3f} points a month")

with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    calls = con.execute("""
        SELECT from_port AS port, min(report_utc) AS first_report, max(report_utc) AS last_report
        FROM reports WHERE vessel = 'Razorbill' AND report_type = 'PORT' AND report_utc BETWEEN ? AND ?
        GROUP BY from_port ORDER BY first_report""",
        [best["after"] - pd.Timedelta(days=45), best["after"]]).df()
print("port calls in the 45 days before the step was first seen:")
print(calls.to_string(index=False))
