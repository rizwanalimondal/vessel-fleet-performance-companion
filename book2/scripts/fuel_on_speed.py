import statsmodels.formula.api as smf

from hullmodel import model_days

days, events = model_days("Skua")
formula = "ln_foc ~ ln_v + ln_disp + hs_head + wind_head_kn + months + " + " + ".join(events)
model = smf.ols(formula, data=days).fit()

low, high = 100 * model.conf_int().loc["months"]
print(f"R-squared {model.rsquared:.3f}, speed exponent {model.params['ln_v']:.2f}")
print(f"fuel at constant speed: {100 * model.params['months']:+.3f} per cent a month "
      f"({low:+.3f} to {high:+.3f})")
