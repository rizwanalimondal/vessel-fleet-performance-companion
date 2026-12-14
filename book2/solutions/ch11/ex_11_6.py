"""Exercise 11.6: a hull statistic from models fitted only to earlier reports."""
import numpy as np
import pandas as pd

from alarms import cusum
from hullmodel import fit, model_days
from scoring import HIDDEN, hull_resets, score

MIN_DAYS_AFTER_EVENT = 30


def forward_hull_statistic(vessel, first_month="2024-01-01"):
    """Residuals of each month from a model fitted to the reports before it, standardised by the
    standard deviation of that model's own residuals."""
    days, events = model_days(vessel)
    pieces = []
    for month in pd.date_range(first_month, days["report_utc"].max(), freq="MS"):
        training = days[days["report_utc"] < month]
        target = days[(days["report_utc"] >= month) & (days["report_utc"] < month + pd.offsets.MonthBegin())]
        if target.empty:
            continue
        known = [name for name in events
                 if training[name].sum() >= MIN_DAYS_AFTER_EVENT]
        model = fit(training, known)
        target = target.copy()
        for name in events:
            if name not in known:
                target[name] = 0          # an event the model cannot yet estimate is treated as absent
        residual = 100 * (target["ln_v"] - model.predict(target))
        pieces.append(pd.DataFrame({"time": target["report_utc"].to_numpy(),
                                    "z": (residual / (100 * model.resid.std())).to_numpy()}))
    return pd.concat(pieces, ignore_index=True)


watch = [(vessel, "hull", forward_hull_statistic, "lower") for vessel in ["Albatross", "Puffin", "Skua"]]
forward = score(7.0, watch=watch)
in_sample = score(7.0)
in_sample = in_sample[in_sample["statistic"] == "hull"]
table = in_sample.merge(forward, on=["vessel", "statistic"], suffixes=("_in_sample", "_forward"))
table["years_forward"] = 2.5
print(table.drop(columns=["h_in_sample", "h_forward"]).to_string(index=False))
