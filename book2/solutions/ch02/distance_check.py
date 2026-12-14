"""Exercise 2.8: reported distance against speed times hours."""


def distance_check(distance_nm, hours, speed_kn):
    """Reported distance less the product of speed and hours, in nautical miles."""
    return distance_nm - speed_kn * hours
