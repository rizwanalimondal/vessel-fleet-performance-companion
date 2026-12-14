"""Exercise 17.3: the scan of Listing 17.3 on laden and ballast days, with a term for loading condition."""
import numpy as np
import pandas as pd
import statsmodels.api as sm

from hull_monthly import calm_sea_days

days = calm_sea_days("Razorbill").reset_index(drop=True)
months = (days["report_utc"] - days["report_utc"].iloc[0]).dt.days.to_numpy() / 30.44
ballast = (days["condition"] == "BALLAST").astype(float).to_numpy()
print(days.groupby("condition")["speed_loss_pct"].agg(["size", "mean", "std"]).round(2).to_string())


def fit(split, with_condition=True):
    step = (np.arange(len(days)) >= split).astype(float)
    columns = [months, step] + ([ballast] if with_condition else [])
    return sm.OLS(days["speed_loss_pct"].to_numpy(), sm.add_constant(np.column_stack(columns)))


for with_condition in [True, False]:
    scan = pd.DataFrame({"split": range(15, len(days) - 15)})
    scan["ssr"] = [fit(split, with_condition).fit().ssr for split in scan["split"]]
    best = scan.loc[scan["ssr"].idxmin()]
    split = int(best["split"])
    close = scan[scan["ssr"] <= 1.02 * best["ssr"]]
    result = fit(split, with_condition).fit(cov_type="HAC", cov_kwds={"maxlags": 7})
    label = "with a ballast term" if with_condition else "without a ballast term"
    print(f"{label}: {len(days)} calm days; best split between {days['report_utc'].iloc[split - 1]:%d %b %Y} "
          f"and {days['report_utc'].iloc[split]:%d %b %Y}; within 2 per cent from "
          f"{days['report_utc'].iloc[int(close['split'].min()) - 1]:%d %b %Y} to "
          f"{days['report_utc'].iloc[int(close['split'].max())]:%d %b %Y}")
    extra = f", ballast {result.params[3]:+.2f} ({result.bse[3]:.2f})" if with_condition else ""
    print(f"  step {result.params[2]:+.2f} points (standard error {result.bse[2]:.2f}); "
          f"trend {result.params[1]:+.3f} points a month{extra}")
