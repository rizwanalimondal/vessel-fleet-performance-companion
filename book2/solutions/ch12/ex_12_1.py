"""Exercise 12.1: the model of Listing 12.1 with and without months."""
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from ml_data import FEATURES, monthly_score, shearwater_days

days = shearwater_days()
train, test = train_test_split(days, test_size=0.2, random_state=1)
for columns in [FEATURES + ["months"], FEATURES]:
    model = HistGradientBoostingRegressor(random_state=1).fit(train[columns], train["ln_v"])
    error = 100 * mean_absolute_error(test["ln_v"], model.predict(test[columns]))
    score, _ = monthly_score(days, 100 * (days["ln_v"] - model.predict(days[columns])))
    print(f"{'with' if 'months' in columns else 'without'} months: test error {error:.2f} per cent,",
          {name: round(float(value), 2) for name, value in score.items()})
