"""CUSUM alarms for performance statistics, with dating of the change (Chapter 11)."""
import numpy as np
import pandas as pd


def standardise(values, reference):
    """Values in units of the reference period's standard deviation about its mean."""
    return (values - reference.mean()) / reference.std()


def cusum(z, times, k=0.5, h=5.0, side="lower", resets=()):
    """One-sided CUSUM of standardised values.

    Returns a table with the statistic, the alarms, and for each alarm the estimated onset:
    the time of the last report at which the statistic stood at zero.
    """
    sign = -1.0 if side == "lower" else 1.0
    resets = sorted(pd.to_datetime(list(resets)))
    statistic, alarm, onset = [], [], []
    s, last_zero, next_reset = 0.0, times[0], 0
    for value, time in zip(z, times):
        while next_reset < len(resets) and time >= resets[next_reset]:
            s, last_zero = 0.0, time
            next_reset += 1
        s = max(0.0, s + sign * value - k)
        if s == 0.0:
            last_zero = time
        fired = s > h
        statistic.append(s)
        alarm.append(fired)
        onset.append(last_zero if fired else pd.NaT)
        if fired:
            s, last_zero = 0.0, time
    return pd.DataFrame({"time": times, "z": z, "cusum": statistic,
                         "alarm": alarm, "onset": onset})


def ar1(n, rho, rng):
    """Standardised series with lag-one autocorrelation rho."""
    shocks = rng.normal(0.0, np.sqrt(1 - rho ** 2), size=n)
    series = np.empty(n)
    series[0] = rng.normal()
    for i in range(1, n):
        series[i] = rho * series[i - 1] + shocks[i]
    return series


def false_alarms_per_year(h, rho, k=0.5, days_per_year=200, years=200, seed=1):
    """Alarms a year raised by a CUSUM on data with no change at all, by simulation."""
    rng = np.random.default_rng(seed)
    z = ar1(days_per_year * years, rho, rng)
    times = pd.date_range("2000-01-01", periods=len(z), freq="D")
    return cusum(z, times, k=k, h=h)["alarm"].sum() / years
