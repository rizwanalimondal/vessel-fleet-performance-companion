pitch_m = 5.95
rpm = 76.9
speed_kn = 12.46

theoretical_kn = pitch_m * rpm / (1852 / 60)
slip = 1 - speed_kn / theoretical_kn
print(f"Theoretical speed {theoretical_kn:.2f} kn, apparent slip {slip:.1%}")
