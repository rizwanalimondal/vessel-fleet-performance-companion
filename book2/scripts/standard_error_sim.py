import numpy as np

rng = np.random.default_rng(2026)
sigma, n, trials = 5.8, 30, 10_000

samples = rng.normal(loc=0.0, scale=sigma, size=(trials, n))
means = samples.mean(axis=1)
print(f"spread of the means {means.std():.3f}, sigma / sqrt(n) {sigma / np.sqrt(n):.3f}")

se = samples.std(axis=1, ddof=1) / np.sqrt(n)
covered = np.abs(means) <= 1.96 * se
print(f"intervals containing the true mean: {covered.mean() * 100:.1f} per cent")
