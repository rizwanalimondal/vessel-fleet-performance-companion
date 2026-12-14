from math import isclose

from distance_check import distance_check

assert isclose(distance_check(312.2, 24.0, 13.01), -0.04, abs_tol=1e-9)   # MV Cormorant, 2 January 2023
assert isclose(distance_check(300.0, 24.0, 12.0), 12.0)
assert isclose(distance_check(0.0, 0.0, 0.0), 0.0)
print("All checks passed.")
