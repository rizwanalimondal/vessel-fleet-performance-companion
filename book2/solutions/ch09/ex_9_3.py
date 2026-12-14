"""Exercise 9.3: coverage of the 1.96-standard-error interval for samples from a skewed distribution."""
import numpy as np

rng = np.random.default_rng(2026)
trials = 10_000
print("shape   skewness     n=10   n=30  n=100")
for shape in [0.25, 0.5, 1.0]:
    true_mean = np.exp(shape ** 2 / 2)
    skewness = (np.exp(shape ** 2) + 2) * np.sqrt(np.exp(shape ** 2) - 1)
    row = []
    for n in [10, 30, 100]:
        samples = rng.lognormal(mean=0.0, sigma=shape, size=(trials, n))
        means = samples.mean(axis=1)
        se = samples.std(axis=1, ddof=1) / np.sqrt(n)
        row.append(np.mean(np.abs(means - true_mean) <= 1.96 * se) * 100)
    print(f"{shape:5.2f}  {skewness:9.2f}  " + "  ".join(f"{share:5.1f}" for share in row))

normal = rng.normal(0.0, 5.8, size=(trials, 10))
covered = np.abs(normal.mean(axis=1)) <= 1.96 * normal.std(axis=1, ddof=1) / np.sqrt(10)
print(f"normal, n=10: {covered.mean() * 100:.1f}")
