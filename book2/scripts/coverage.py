import numpy as np

from uncertainty import bootstrap_difference, difference


def ar1(n, rho, sigma, rng):
    """A series in which each value is correlated with the last, standard deviation sigma."""
    shocks = rng.normal(0.0, sigma * np.sqrt(1 - rho ** 2), size=n)
    series = np.empty(n)
    series[0] = rng.normal(0.0, sigma)
    for i in range(1, n):
        series[i] = rho * series[i - 1] + shocks[i]
    return series


rng = np.random.default_rng(19030)
true_change, sigma, rho, trials = 11.6, 5.8, 0.45, 400
for n_before, n_after in [(38, 19), (120, 120)]:
    hits = {"independent": 0, "r from window": 0, "r from record": 0, "block bootstrap": 0}
    for trial in range(trials):
        before = ar1(n_before, rho, sigma, rng)
        after = true_change + ar1(n_after, rho, sigma, rng)
        intervals = {"independent": difference(before, after, r=0)[2],
                     "r from window": difference(before, after)[2],
                     "r from record": difference(before, after, r=rho)[2],
                     "block bootstrap": bootstrap_difference(before, after, repeats=500, seed=trial)}
        for name, (low, high) in intervals.items():
            hits[name] += low <= true_change <= high
    print(f"{n_before} and {n_after} days:",
          {name: f"{count / trials * 100:.0f}%" for name, count in hits.items()})
