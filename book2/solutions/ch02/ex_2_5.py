"""Exercise 2.5: the analysis of Section 2.11 with wave limits of 1, 2 and 3 m."""
from statistics import correlation

from admiralty_quarters import quarterly, summary

for limit in [1.0, 2.0, 3.0]:
    rows = summary(quarterly(limit))
    used = sum(r[1] for r in rows)
    r = correlation([row[2] for row in rows], [1 / row[4] for row in rows])
    print(f"waves up to {limit} m: {used} reports in {len(rows)} quarters, correlation with 1/F {r:.2f}")
