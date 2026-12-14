rob_t = [2157.5, 2125.8, 2093.6, 2062.2, 2030.5, 1999.1]
me_t = [29.74, 29.52, 29.39, 29.43, 29.65, 29.65]
ae_t = [2.05, 2.21, 1.95, 2.18, 2.19, 2.10]
boiler_t = [0.00, 0.00, 0.85, 0.00, 0.00, 0.00]

for day in range(1, len(rob_t)):
    consumed = me_t[day] + ae_t[day] + boiler_t[day]
    expected = rob_t[day - 1] - consumed
    gap = expected - rob_t[day]
    print(f"Day {day}: expected {expected:7.1f} t, reported {rob_t[day]:7.1f} t, gap {gap:+.2f} t")
