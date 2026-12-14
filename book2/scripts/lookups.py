"""The CII reduction factor and EU ETS surrender share for each year, as the constants file gives them."""
from constants import constant, load_constants

table = load_constants()
for year in range(2023, 2032):
    values = []
    for name in ["cii_z_pct", "eu_ets_surrender_share"]:
        try:
            values.append(f"{constant(table, name, f'{year}-07-01'):g}")
        except LookupError:
            values.append("none")
    print(year, *values)
