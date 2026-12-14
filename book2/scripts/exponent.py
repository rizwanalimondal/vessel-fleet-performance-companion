from math import log

speed_1_kn, power_1_kw = 12.0, 5480
speed_2_kn, power_2_kw = 13.0, 7080

n = log(power_2_kw / power_1_kw) / log(speed_2_kn / speed_1_kn)
print(f"Speed-power exponent between 12 and 13 knots: {n:.2f}")
