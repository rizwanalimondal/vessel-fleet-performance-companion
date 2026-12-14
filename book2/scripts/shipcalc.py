"""Calculations for single noon reports of the companion fleet."""

KNOT_M_PER_MIN = 1852 / 60    # one knot in metres per minute
ISO_LCV = 42.7                # reference lower calorific value, MJ/kg


def mean_draught(fwd_m, aft_m):
    """Mean of the forward and aft draughts, in metres."""
    return (fwd_m + aft_m) / 2


def displacement(draught_m, table):
    """Displacement in tonnes, interpolated in a hydrostatic table.

    table is a list of (draught_m, displacement_t) pairs in rising order.
    """
    for (t1, d1), (t2, d2) in zip(table, table[1:]):
        if t1 <= draught_m <= t2:
            return d1 + (draught_m - t1) / (t2 - t1) * (d2 - d1)
    raise ValueError(f"draught {draught_m} m is outside the table")


def admiralty_coefficient(disp_t, speed_kn, power_kw):
    """Admiralty coefficient: displacement^(2/3) * speed^3 / power."""
    return disp_t ** (2 / 3) * speed_kn ** 3 / power_kw


def apparent_slip(speed_kn, rpm, pitch_m):
    """Apparent slip as a fraction of the propeller's theoretical advance."""
    theoretical_kn = pitch_m * rpm / KNOT_M_PER_MIN
    return 1 - speed_kn / theoretical_kn


def sfoc(foc_t, power_kw, hours, lcv_mj_kg):
    """Specific fuel oil consumption in g/kWh, corrected to an LCV of 42.7 MJ/kg."""
    grams = foc_t * 1_000_000
    energy_kwh = power_kw * hours
    return grams / energy_kwh * lcv_mj_kg / ISO_LCV


def power_at_speed(speed_kn, k, n):
    """Power in kW from the speed-power law P = k * V**n."""
    return k * speed_kn ** n
