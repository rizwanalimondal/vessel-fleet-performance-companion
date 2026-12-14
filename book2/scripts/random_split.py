from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from ml_data import FEATURES, monthly_score, shearwater_days

days = shearwater_days()
columns = FEATURES + ["months"]
train, test = train_test_split(days, test_size=0.2, random_state=1)

model = HistGradientBoostingRegressor(random_state=1)
model.fit(train[columns], train["ln_v"])
predicted = model.predict(test[columns])
print(f"{len(train)} training days, {len(test)} test days")
print(f"test R-squared {r2_score(test['ln_v'], predicted):.3f}, "
      f"mean absolute error {100 * mean_absolute_error(test['ln_v'], predicted):.2f} per cent")

residual = 100 * (days["ln_v"] - model.predict(days[columns]))
score, monthly = monthly_score(days, residual)
print({name: round(float(value), 2) for name, value in score.items()})
