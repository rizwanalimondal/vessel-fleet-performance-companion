import statsmodels.formula.api as smf

from hullmodel import TERMS, fit, model_days
from uncertainty import lag1

days, events = model_days("Skua")
formula = "ln_v ~ " + TERMS + "".join(f" + {name}" for name in events)
ordinary = smf.ols(formula, data=days).fit()
robust = fit(days, events)

for term in ["months"] + events:
    print(f"{term:22} estimate {100 * ordinary.params[term]:+.3f}   standard error: "
          f"ordinary {100 * ordinary.bse[term]:.3f}, HAC {100 * robust.bse[term]:.3f}")
print("lag-one autocorrelation of the residuals", round(lag1(robust.resid), 2))
