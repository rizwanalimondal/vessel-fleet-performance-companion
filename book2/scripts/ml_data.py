"""MV Shearwater's sea days for the models of Chapter 12, with the true speed change."""
import numpy as np
import pandas as pd

from hullmodel import model_days

FEATURES = ["ln_power", "ln_disp", "hs_head", "wind_head_kn"]


def shearwater_days():
    days, events = model_days("Shearwater")
    days = days[days["shaft_power_kw"] > 0].copy()
    days["ln_power"] = np.log(days["shaft_power_kw"])
    truth = pd.read_csv("data/truth/fleet/truth_reports.csv")[["report_id", "speed_loss_true_pct"]]
    days = days.merge(truth, on="report_id", validate="one_to_one")
    return days.sort_values("report_utc").reset_index(drop=True)


def monthly_score(days, residual_pct):
    """Monthly mean residual against the true speed change, both relative to their first year."""
    monthly = pd.DataFrame({"time": days["report_utc"], "model": residual_pct,
                            "true": days["speed_loss_true_pct"]})
    monthly = monthly.set_index("time").resample("MS").mean().dropna()
    monthly = monthly - monthly.iloc[:12].mean()
    return {"correlation": monthly["model"].corr(monthly["true"]),
            "mean_abs_difference": (monthly["model"] - monthly["true"]).abs().mean(),
            "model_spread": monthly["model"].std(), "true_spread": monthly["true"].std()}, monthly
