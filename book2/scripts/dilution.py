import numpy as np

rng = np.random.default_rng(5)
n_true, days = 3.2, 600

ln_v_true = np.log(rng.uniform(11.0, 14.0, size=days))
ln_fuel_true = n_true * ln_v_true
for speed_error, fuel_error in [(0.0, 0.03), (0.02, 0.03), (0.04, 0.03), (0.04, 0.0)]:
    ln_v = ln_v_true + rng.normal(0, speed_error, size=days)
    ln_fuel = ln_fuel_true + rng.normal(0, fuel_error, size=days)
    fuel_on_speed = np.polyfit(ln_v, ln_fuel, 1)[0]
    speed_on_fuel = 1 / np.polyfit(ln_fuel, ln_v, 1)[0]
    print(f"errors: speed {speed_error:.2f}, fuel {fuel_error:.2f}  ->  exponent from "
          f"fuel on speed {fuel_on_speed:.2f}, from speed on fuel {speed_on_fuel:.2f}")
