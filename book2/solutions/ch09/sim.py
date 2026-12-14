"""The simulation of Listing 9.7 as functions, for the exercises of Chapter 9."""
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


def ordinary_bootstrap(before, after, repeats=500, seed=1):
    """95 per cent interval for the difference of two means, resampling single days."""
    rng = np.random.default_rng(seed)
    changes = [rng.choice(after, size=len(after)).mean() - rng.choice(before, size=len(before)).mean()
               for _ in range(repeats)]
    return tuple(np.percentile(changes, [2.5, 97.5]))


METHODS = {
    "independent": lambda b, a, rho, trial: difference(b, a, r=0)[2],
    "r from window": lambda b, a, rho, trial: difference(b, a)[2],
    "r from record": lambda b, a, rho, trial: difference(b, a, r=rho)[2],
    "block bootstrap": lambda b, a, rho, trial: bootstrap_difference(b, a, repeats=500, seed=trial),
    "ordinary bootstrap": lambda b, a, rho, trial: ordinary_bootstrap(b, a, seed=trial),
}


def coverage(n_before, n_after, rho, methods, trials, sigma=5.8, true_change=11.6, seed=19030):
    """Share of trials, in per cent, in which each method's interval contains the true change."""
    rng = np.random.default_rng(seed)
    hits = dict.fromkeys(methods, 0)
    for trial in range(trials):
        before = ar1(n_before, rho, sigma, rng)
        after = true_change + ar1(n_after, rho, sigma, rng)
        for name in methods:
            low, high = METHODS[name](before, after, rho, trial)
            hits[name] += low <= true_change <= high
    return {name: count / trials * 100 for name, count in hits.items()}
