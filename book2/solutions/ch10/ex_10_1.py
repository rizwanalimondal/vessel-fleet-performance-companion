"""Exercise 10.1: the full summary of MT Skua's hull model."""
from hullmodel import fit, model_days

days, events = model_days("Skua")
model = fit(days, events)
print(model.summary(slim=False))
print("1 / coefficient of ln_foc:", round(1 / model.params["ln_foc"], 3))
print("residual standard deviation:", round(100 * model.resid.std(), 2), "per cent")
