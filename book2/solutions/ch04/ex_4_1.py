"""Exercise 4.1: the checks of test_units.py run against a wind_from_uv with its sign changed."""
import numpy as np

import units


def towards(u_ms, v_ms):
    """The faulty version: the direction towards which the air moves."""
    return np.hypot(u_ms, v_ms) * units.KN_PER_MS, np.degrees(np.arctan2(u_ms, v_ms)) % 360


units.wind_from_uv = towards
for u, v, expected in [(0.0, -10.0, 0.0), (9.28, 10.19, 222.3)]:
    direction = units.wind_from_uv(u, v)[1]
    print(f"u {u:5.2f}, v {v:6.2f}: {direction:5.1f} degrees, expected {expected}: "
          f"{'passes' if abs(direction - expected) < 0.1 else 'fails'}")
