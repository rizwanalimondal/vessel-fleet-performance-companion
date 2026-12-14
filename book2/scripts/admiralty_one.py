# Admiralty coefficient for MV Cormorant's noon report of 2 January 2023

draught_m = (13.28 + 13.82) / 2
disp_t = 83012 + (draught_m - 13.1) / 0.5 * (86504 - 83012)
speed_kn = 12.46
power_kw = 6700

coefficient = disp_t ** (2 / 3) * speed_kn ** 3 / power_kw
print(coefficient)
