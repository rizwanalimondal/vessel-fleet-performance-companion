"""Uncertainty of means and differences of means for autocorrelated data (Chapter 9)."""
import numpy as np

Z95 = 1.96      # half-width of a 95 per cent interval in standard errors


def lag1(values):
    """Lag-one autocorrelation: the correlation of each value with the next."""
    values = np.asarray(values, dtype=float)
    return np.corrcoef(values[:-1], values[1:])[0, 1]


def effective_n(n, r):
    """Approximate number of independent values among n with lag-one autocorrelation r."""
    r = max(r, 0.0)
    return n * (1 - r) / (1 + r)


def se_mean(values, r=None):
    """Standard error of the mean. r is the lag-one autocorrelation: None estimates it
    from the values themselves, and 0 treats the values as independent."""
    if r is None:
        r = lag1(values)
    return np.std(values, ddof=1) / np.sqrt(effective_n(len(values), r))


def difference(before, after, r=None):
    """Difference of two means with its standard error and 95 per cent interval."""
    change = np.mean(after) - np.mean(before)
    se = np.hypot(se_mean(before, r), se_mean(after, r))
    return change, se, (change - Z95 * se, change + Z95 * se)


def block_bootstrap(values, block, rng):
    """One resample of a series, made of randomly chosen runs of `block` consecutive values."""
    values = np.asarray(values, dtype=float)
    starts = rng.integers(0, len(values) - block + 1, size=len(values) // block + 1)
    return np.concatenate([values[s:s + block] for s in starts])[:len(values)]


def bootstrap_difference(before, after, block=7, repeats=2000, seed=1):
    """95 per cent interval for the difference of two means by the block bootstrap."""
    rng = np.random.default_rng(seed)
    changes = [block_bootstrap(after, block, rng).mean() - block_bootstrap(before, block, rng).mean()
               for _ in range(repeats)]
    return tuple(np.percentile(changes, [2.5, 97.5]))


def minimum_detectable_change(se_difference):
    """Smallest true change detected with 80 per cent power at the 5 per cent level."""
    return 2.8 * se_difference
