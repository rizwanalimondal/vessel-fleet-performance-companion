"""Exercise 10.3: regression dilution for three spreads of true speed, speed error 0.03."""
import numpy as np

rng = np.random.default_rng(5)
n_true, days, speed_error, fuel_error = 3.2, 600, 0.03, 0.03

for low, high in [(11.0, 12.0), (11.0, 14.0), (9.0, 15.0)]:
    ln_v_true = np.log(rng.uniform(low, high, size=days))
    ln_v = ln_v_true + rng.normal(0, speed_error, size=days)
    ln_fuel = n_true * ln_v_true + rng.normal(0, fuel_error, size=days)
    fuel_on_speed = np.polyfit(ln_v, ln_fuel, 1)[0]
    speed_on_fuel = 1 / np.polyfit(ln_fuel, ln_v, 1)[0]
    spread = ln_v_true.var()
    attenuation = spread / (spread + speed_error ** 2)
    print(f"{low:4.0f} to {high:2.0f} kn: sd of ln v {np.sqrt(spread):.3f}, reliability {attenuation:.2f}, "
          f"predicted {n_true * attenuation:.2f}; fuel on speed {fuel_on_speed:.2f}, "
          f"speed on fuel {speed_on_fuel:.2f}")
