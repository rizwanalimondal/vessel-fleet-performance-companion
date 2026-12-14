"""Exercise 9.1: the simulation of Listing 9.7 with 400 and with 2,000 trials."""
import numpy as np

from sim import coverage

methods = ["independent", "r from window", "r from record", "block bootstrap"]
for n_before, n_after in [(38, 19), (120, 120)]:
    for trials in [400, 2000]:
        result = coverage(n_before, n_after, 0.45, methods, trials)
        print(f"{n_before} and {n_after} days, {trials} trials:",
              "  ".join(f"{name} {share:.1f}" for name, share in result.items()))

for share in [95, 75]:
    for trials in [400, 2000]:
        print(f"standard error of a coverage of {share}% from {trials} trials: "
              f"{np.sqrt(share * (100 - share) / trials):.1f} points")
