"""Checks of shipcalc against values worked by hand in Chapter 2."""
from math import isclose

from shipcalc import (admiralty_coefficient, apparent_slip, displacement,
                      mean_draught, power_at_speed, sfoc)

table = [(13.1, 83012.0), (13.6, 86504.0)]

assert isclose(mean_draught(13.28, 13.82), 13.55)
assert isclose(displacement(13.55, table), 86154.8)
assert isclose(admiralty_coefficient(86154.8, 12.46, 6700), 563.2, abs_tol=0.1)
assert isclose(apparent_slip(12.6, 68, 6.5), 0.120, abs_tol=0.001)
assert isclose(sfoc(29.74, 6700, 24, 40.9), 177.1, abs_tol=0.1)
assert isclose(power_at_speed(12.0, 1.939, 3.20), 5500, rel_tol=0.005)

try:
    displacement(17.0, table)
except ValueError:
    pass
else:
    raise AssertionError("a draught outside the table was accepted")

print("All checks passed.")
