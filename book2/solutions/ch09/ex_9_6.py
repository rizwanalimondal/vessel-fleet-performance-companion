"""Exercise 9.6: coverage of the independent method against autocorrelation, windows of 60 days."""
import numpy as np
from scipy.stats import norm

import plots
from sim import coverage

rhos = [0.0, 0.2, 0.45, 0.7, 0.9]
simulated = [coverage(60, 60, rho, ["independent"], trials=2000)["independent"] for rho in rhos]
factor = [np.sqrt((1 - rho) / (1 + rho)) for rho in rhos]
predicted = [(2 * norm.cdf(1.96 * k) - 1) * 100 for k in factor]
for rho, share, k, expected in zip(rhos, simulated, factor, predicted):
    print(f"rho {rho:4.2f}: simulated {share:5.1f}%, factor {k:.3f}, predicted {expected:5.1f}%")

plots.use_style()
fig, (ax,) = plots.figure(rows=1, height_in=2.4)
fine = np.linspace(0, 0.9, 91)
ax.plot(fine, (2 * norm.cdf(1.96 * np.sqrt((1 - fine) / (1 + fine))) - 1) * 100,
        color="0.45", linestyle="--", label="predicted from the factor")
ax.plot(rhos, simulated, linestyle="none", marker="o", color="black", label="simulated")
ax.axhline(95, color="0.72", linewidth=0.8)
ax.set_xlabel("Lag-one autocorrelation")
ax.set_ylabel("Coverage of a nominal\n95 per cent interval (%)")
ax.legend(frameon=False)
plots.save(fig, "ex_9_6_coverage")
