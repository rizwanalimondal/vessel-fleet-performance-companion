"""Exercise 9.4: the ordinary bootstrap added to the simulation of Listing 9.7."""
from sim import coverage

methods = ["independent", "ordinary bootstrap", "block bootstrap"]
for rho in [0.45, 0.0]:
    for n_before, n_after in [(38, 19), (120, 120)]:
        result = coverage(n_before, n_after, rho, methods, trials=400)
        print(f"rho {rho}, {n_before} and {n_after} days:",
              "  ".join(f"{name} {share:.1f}" for name, share in result.items()))
