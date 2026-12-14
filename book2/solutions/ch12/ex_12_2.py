"""Exercise 12.2: a seven-day mean of speed over the ground, centred and trailing."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split

from ml_data import FEATURES, shearwater_days

days = shearwater_days()
sog = days.set_index("report_utc")["speed_og_kn"]
days["sog_7d_centred"] = sog.rolling("7D", center=True).mean().to_numpy()
days["sog_7d_past"] = sog.shift(1).rolling("7D").mean().to_numpy()     # the seven days before the report


def error_pct(train, test, columns, test_columns=None):
    model = HistGradientBoostingRegressor(random_state=1).fit(train[columns], train["ln_v"])
    x = test[test_columns or columns].set_axis(columns, axis=1)
    return 100 * np.abs(test["ln_v"] - model.predict(x)).mean()


def next_month(columns, test_columns=None):
    errors = []
    for month in pd.date_range("2024-01-01", "2026-06-01", freq="MS"):
        past = days[days["report_utc"] < month]
        coming = days[(days["report_utc"] >= month) & (days["report_utc"] < month + pd.DateOffset(months=1))]
        if len(coming) >= 5:
            errors.append(error_pct(past, coming, columns, test_columns))
    return np.mean(errors)


train, test = train_test_split(days, test_size=0.2, random_state=1)
for label, columns, in_service in [
        ("four features", FEATURES, None),
        ("with the centred mean", FEATURES + ["sog_7d_centred"], None),
        ("centred in training, past seven days in service", FEATURES + ["sog_7d_centred"],
         FEATURES + ["sog_7d_past"]),
        ("past seven days throughout", FEATURES + ["sog_7d_past"], None)]:
    print(f"{label:50} random split {error_pct(train, test, columns, in_service):.2f} per cent, "
          f"next month {next_month(columns, in_service):.2f} per cent")
