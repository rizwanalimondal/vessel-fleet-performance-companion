import numpy as np

from hullmodel import model_days

days, events = model_days("Skua")
x, y = days["ln_foc"].to_numpy(), days["ln_v"].to_numpy()

slope = np.sum((x - x.mean()) * (y - y.mean())) / np.sum((x - x.mean()) ** 2)
intercept = y.mean() - slope * x.mean()
residual = y - (intercept + slope * x)
r_squared = 1 - np.sum(residual ** 2) / np.sum((y - y.mean()) ** 2)

print(f"by hand:  slope {slope:.4f}, intercept {intercept:.4f}, R-squared {r_squared:.3f}")
print("np.polyfit:", np.round(np.polyfit(x, y, 1), 4))
print(f"speed exponent {1 / slope:.2f}")
