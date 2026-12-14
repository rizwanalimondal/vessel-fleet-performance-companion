"""Reproduces the numerical results in *Vessel and Fleet Performance Analytics
and Management* (third draft). Each check prints the computed value and the
value quoted in the text, and fails if they disagree beyond the stated tolerance.

Run: python worked_examples.py
"""
import math

KN = 0.514444  # m/s per knot
G = 9.81
RHO_SW = 1025.0
RHO_AIR = 1.225

results = []


def check(label, computed, quoted, rel_tol=0.01):
    ok = math.isclose(computed, quoted, rel_tol=rel_tol, abs_tol=1e-9)
    results.append(ok)
    print(f"{'OK ' if ok else 'BAD'} {label}: computed {computed:,.4g}, text {quoted:,.4g}")


def power_increase(speed_loss, n=3.0):
    return (1.0 / (1.0 - speed_loss)) ** n - 1.0


def shaft_power_kw(rpm, torque_knm):
    return 2 * math.pi * rpm * torque_knm / 60.0


def n_eff(n, rho1):
    return n * (1 - rho1) / (1 + rho1)


def fueleu_penalty(cb_g, ghgie_actual, n_consecutive=1):
    return abs(cb_g) / (ghgie_actual * 41_000) * 2_400 * (1 + (n_consecutive - 1) / 10)


print("Chapter 1")
check("Cape Enterprise fuel t/d", 11_600 * 24 * 168 / 1e6, 46.8)
vth = 6.5 * 68 / 60 / KN
check("theoretical speed kn", vth, 14.32)
check("slip from STW", 1 - 12.6 / vth, 0.120)
check("slip from SOG", 1 - 10.4 / vth, 0.274)
check("claim hours lost", 64 - 64 * 10.4 / 12.0, 8.53)
check("performance ratio", 11_350 / 11_480, 0.989, 0.001)
pd = 11_600 * 0.99
check("delivered power", pd, 11_484)
check("total resistance kN", pd * 0.68 / (12.6 * KN) / 1, 1_205)
check("Fn Capesize", 12.6 * KN / math.sqrt(G * 289), 0.12, 0.02)
for s, n, q in [(0.012, 3, 0.037), (0.03, 3, 0.096), (0.05, 4, 0.228), (0.017, 3.5, 0.062)]:
    check(f"power increase s={s} n={n}", power_increase(s, n), q, 0.02)
check("Admiralty ballast/laden", (105_000 / 200_000) ** (2 / 3), 0.65, 0.01)
check("15% slower, fuel per day saving", 1 - 0.85 ** 3, 0.39, 0.02)
check("15% slower, fuel per mile saving", 1 - 0.85 ** 2, 0.28, 0.02)
check("log bias 0.3 kn power error", (12.5 / 12.2) ** 3 - 1, 0.076, 0.02)

print("\nChapter 2")
raa = 0.5 * RHO_AIR * 1_350 * (0.85 * 15 ** 2 - 0.70 * (20 * KN) ** 2)
check("wind resistance kN", raa / 1000, 96.9)
check("wind power kW", raa * 20 * KN / 0.70 / 1000, 1_424)
r_awl = RHO_SW * G * 2.0 ** 2 * 32.26 * math.sqrt(32.26 / 70) / 16      # Cormorant, L_BWL 70 m
check("STAWAVE-1 kN", r_awl / 1000, 55)
check("STAWAVE-1 power kW", r_awl * 13 * KN / 0.7 / 1000, 525, 0.02)
check("STAWAVE-1 share of laden power", r_awl * 13 * KN / 0.7 / 1000 / (1.938787 * 13 ** 3.199508), 0.07, 0.08)
check("exercise 2.3, 1.25 m", r_awl * (1.25 / 2) ** 2 / 1000, 21.5)
vx, vy = 20 * math.sin(math.radians(210)), 20 * math.cos(math.radians(210)) + 12
check("true wind speed kn", math.hypot(vx, vy), 11.3)
check("true wind from (deg)", (math.degrees(math.atan2(vx, vy)) + 180) % 360, 62, 0.02)
check("Aframax depth limit m", 3 * math.sqrt(44 * 14.8), 76.6)
ne = n_eff(480, 0.8)
check("log check n_eff", ne, 53, 0.01)
check("log check SE", 0.55 / math.sqrt(ne), 0.075, 0.01)

print("\nChapter 3")
check("averaging error", (11 ** 3 + 15 ** 3) / 2 / 13 ** 3 - 1, 0.071, 0.01)
check("Chittagong vessel A excess t", 28 * 0.12 * 40, 134.4)
check("supply/return net error %", math.hypot(12, 3) / 1800 * 100, 0.69, 0.02)
p_true = shaft_power_kw(78, 1450)
p_drift = shaft_power_kw(78, 1490)
check("torque true kW", p_true, 11_844)
check("torque drift error %", (p_drift / p_true - 1) * 100, 2.76, 0.01)

print("\nChapter 4")
blocks = 16_400 * 6
remaining = blocks * 0.72 * 0.62 * 0.88 * 0.91 * 0.96
check("Aframax blocks remaining", remaining, 33_769, 0.001)
check("Aframax in-service power", power_increase(0.038), 0.123, 0.01)
check("ISO period SE", 3 / math.sqrt(n_eff(2_800, 0.9)), 0.25, 0.02)

print("\nChapter 5")
check("CUSUM alarm day", math.ceil(10 / (4 - 1.25)), 4)
check("MDC points", 2.8 * math.sqrt(2) * 0.25, 1.0, 0.02)
check("SFOC example", 181 * 41_200 / 42_700, 174.6, 0.001)
check("annual SE", 3 / math.sqrt(n_eff(365, 0.5)), 0.27, 0.02)

print("\nChapter 6")
a = 30 * 0.004 / 30
check("optimal interval days", math.sqrt(2 * 35_000 / (600 * a)), 171, 0.01)
check("carbon per tonne USD", 0.3 * 3.114 * 80 * 1.08, 81, 0.01)
check("optimal interval with carbon", math.sqrt(2 * 35_000 / (681 * a)), 160, 0.01)
check("fleet excess t", 20 * 30 * power_increase(0.012) * 150, 3_320, 0.01)
check("fleet ETS EUR", 3_320 * 0.12 * 3.114 * 80, 99_000, 0.01)
t0 = 3_250 / 18
tn = 1_560 / 18
tgs = t0 - tn
stw = 1_800 / tgs - 2.5
h = 110 / 24
saved = t0 * h - tn * h - tgs * h * (stw / 18) ** 3
check("routing STW", stw, 16.67, 0.001)
check("routing fuel saved t", saved, 88.4, 0.01)
check("routing ETS EUR", saved * 3.114 * 0.5 * 90, 12_400, 0.01)

print("\nChapter 7")
check("Ultramax time lost h", 4_104 / 12 - 4_104 / 13, 26.3, 0.01)
lost = 6_864 / 13 - 6_864 / 13.5
check("Capesize time lost h", lost, 19.56, 0.001)
check("Capesize net claim USD", lost * 1_500 - 1.9 * 22 * 620, 3_424, 0.01)

print("\nChapter 8")
fuel = 120 / (18 * 24) * (10_000 + 0.5 * 83_000) + 160
check("Alpha in-scope fuel t", fuel, 14_466, 0.001)
check("Alpha ETS EUR", fuel * 3.114 * 85, 3.83e6, 0.01)
energy_mj = fuel * 41_000
lcv_b = 0.3 * 37.2 + 0.7 * 41.0
mass_b = energy_mj / 1000 / lcv_b
check("Beta fuel t", mass_b, 14_880, 0.001)
check("Beta ETS EUR", mass_b * 0.7 * 3.114 * 85, 2.76e6, 0.01)
intensity_b = (0.7 * 41.0 * 91.6 + 0.3 * 37.2 * 15.0) / lcv_b
check("Beta intensity", intensity_b, 70.2, 0.001)
cb_a = (91.16 * 0.98 - 91.6) * energy_mj
check("Alpha CB tCO2e", cb_a / 1e6, -1_342, 0.001)
check("Alpha penalty first year", fueleu_penalty(cb_a, 91.6, 1), 858_000, 0.01)
check("Alpha penalty second year", fueleu_penalty(cb_a, 91.6, 2), 944_000, 0.01)
cb_b = (91.16 * 0.98 - round(intensity_b, 1)) * energy_mj   # as printed, with the intensity rounded to 70.2
check("Beta CB tCO2e", cb_b / 1e6, 11_350, 0.001)
check("meter error CII %", (18_000 / 0.945 - 18_000) / 18_000 * 100, 5.8, 0.01)


print("\nThird draft additions")
check("speed-loss to power, 2.08 % at n=3.2", power_increase(0.0208, 3.2), 0.070, 0.02)
check("Cormorant claim time lost h", 10_924 / 11.7436 - 10_924 / 12.0, 19.9, 0.02)
check("Cormorant claim value $", (10_924 / 11.7436 - 10_924 / 12.0) / 24 * 14_500, 12_010, 0.02)
check("claim consumption limits", 26.0 * 1.05, 27.3)
check("CUSUM h2 in sigma", 11.3 / 1.32, 8.5, 0.01)
check("fault fuel value $", 111 * 600, 67_000, 0.01)
check("idle clean payback sea days", 35_000 / (1.64 * 600), 36, 0.02)
check("idle clean net saving $", 173 * 600 - 35_000, 69_000, 0.01)
check("ETS carbon per tonne fuel, 50 % scope", 3.114 * 80 * 1.08 * 0.5, 135, 0.01)
check("speed optimum V* (aux added to time value)",
      ((16_000 + 560 * 2.2) / ((3.199508 - 1) * 560 * 1.938787 * 24 * 170 / 1e6)) ** (1 / 3.199508), 10.4, 0.02)
check("T* +30 % cost penalty", (1 / 1.3 + 1.3) / 2 - 1, 0.035, 0.03)
check("CII speed factor to cut 9.9 %", (7_115 * 0.9447 ** 2.2 + 619 / 0.9447 + 354) / 8_088, 1 - 0.099, 0.002)
check("Cormorant CII 2026 H1 ratio", 3.946 / 3.714, 1.062, 0.002)
check("Petrel B30 per tonne deficit cut t", (91.6 - 70.2) * 39_860 / 1e6, 0.85, 0.01)
check("Petrel B30 tonnes", 258 / ((91.6 - 70.2) * 39_860 / 1e6), 300, 0.02)
check("Petrel polish MDC", 2.8 * (2.12 + 0.22) / 2 / 1.96, 1.7, 0.03)
check("UCOME energy share to reach 89.3368", (91.46 - 91.16 * 0.98) / (91.46 - 15), 0.028, 0.03)
check("2030 share", (91.5 - 91.16 * 0.94) / (91.5 - 15), 0.076, 0.02)
check("2035 share", (91.5 - 91.16 * 0.855) / (91.5 - 15), 0.177, 0.02)
check("Admiralty ballast prediction kW", 1.938787 * 12 ** 3.199508 * (45_608 / 92_328) ** (2 / 3), 3_437, 0.01)
check("logger SE (lag-one)", 1.42 / math.sqrt(493), 0.064, 0.02)
check("exercise 7.7 half-width", 2.228 * 0.3153 / math.sqrt(11), 0.21, 0.02)

print(f"\n{sum(results)} of {len(results)} checks passed")
if not all(results):
    raise SystemExit(1)
