"""Exercise 10.4: a square term in ln_foc for MT Skua's hull model."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from hullmodel import TERMS, fit, model_days

days, events = model_days("Skua")
days["ln_foc_c"] = days["ln_foc"] - days["ln_foc"].mean()      # centred, so the square is not collinear
linear = fit(days, events)
formula = ("ln_v ~ " + TERMS + " + I(ln_foc_c ** 2)" + "".join(f" + {name}" for name in events))
square = smf.ols(formula, data=days).fit(cov_type="HAC", cov_kwds={"maxlags": 7})

for name, model in [("linear", linear), ("with square", square)]:
    days[f"res_{name}"] = 100 * model.resid
    low, high = 100 * model.conf_int().loc["months"]
    print(f"{name:12} months {100 * model.params['months']:+.3f} ({low:+.3f} to {high:+.3f}), "
          f"residual sd {100 * model.resid.std():.2f}, AIC {model.aic:.1f}")
print("square term:", round(square.params["I(ln_foc_c ** 2)"], 4),
      "p", round(square.pvalues["I(ln_foc_c ** 2)"], 4))

fitted = np.exp(linear.fittedvalues)
bands = pd.cut(fitted, [10, 11.5, 12, 12.5, 13, 15])
print(days.groupby(bands, observed=True)[["res_linear", "res_with square"]].agg(["count", "mean"]).round(2)
      .drop(columns=("res_with square", "count")).to_string())

# the local exponent 1 / (d ln v / d ln foc) at the 10th, 50th and 90th percentiles of fuel
b1, b2 = square.params["ln_foc"], square.params["I(ln_foc_c ** 2)"]
for q in [0.1, 0.5, 0.9]:
    x = days["ln_foc_c"].quantile(q)
    print(f"fuel percentile {q:.0%}: speed {np.exp(days['ln_v'].quantile(q)):.1f} kn, "
          f"local exponent {1 / (b1 + 2 * b2 * x):.2f}")
