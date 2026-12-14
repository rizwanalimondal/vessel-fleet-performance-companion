#!/bin/sh
# Exercise 13.5: the new tests pass on the real functions and fail on deliberately broken copies.
# Run from the project folder; PYTHON names the interpreter.
PYTHON=${PYTHON:-python}
run() { $PYTHON -m pytest -q -p no:cacheprovider -o pythonpath="$1" solutions/ch13/test_boundaries.py 2>&1 | tail -1; }
echo "real functions: $(run scripts)"
broken=$(mktemp -d)
cp scripts/*.py "$broken"
sed -i 's|return math.floor(lon_deg / 15 + 0.5)|return round(lon_deg / 15)|' "$broken/units.py"
echo "zone_offset with round(): $(run "$broken")"
cp scripts/units.py "$broken"
sed -i 's|return math.floor(lon_deg / 15 + 0.5)|return math.floor(lon_deg / 15)|' "$broken/units.py"
echo "zone_offset without + 0.5: $(run "$broken")"
cp scripts/units.py "$broken"
sed -i 's| \& (t\["bunkered_mt"\] == 0) \& ~step| \& ~step|' "$broken/quality.py"
echo "fuel_gap without the bunker condition: $(run "$broken")"
rm -rf "$broken"
