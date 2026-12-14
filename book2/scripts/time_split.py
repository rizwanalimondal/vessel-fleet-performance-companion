import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import train_test_split

from ml_data import FEATURES, shearwater_days

days = shearwater_days()


def error_pct(train, test, columns):
    model = HistGradientBoostingRegressor(random_state=1).fit(train[columns], train["ln_v"])
    return 100 * np.abs(test["ln_v"] - model.predict(test[columns])).mean()


for columns in [FEATURES, FEATURES + ["months"]]:
    train, test = train_test_split(days, test_size=0.2, random_state=1)
    random_error = error_pct(train, test, columns)

    errors = []
    for month in pd.date_range("2024-01-01", "2026-06-01", freq="MS"):
        past = days[days["report_utc"] < month]
        coming = days[(days["report_utc"] >= month) & (days["report_utc"] < month + pd.DateOffset(months=1))]
        if len(coming) >= 5:
            errors.append(error_pct(past, coming, columns))
    print(f"{len(columns)} features: random split {random_error:.2f} per cent, "
          f"next month {np.mean(errors):.2f} per cent over {len(errors)} months")
