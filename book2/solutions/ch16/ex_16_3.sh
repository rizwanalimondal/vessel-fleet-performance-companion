#!/bin/sh
# Exercise 16.3: the test on the real report tables, and on a copy with one name misspelt in status.csv.
PYTHON=${PYTHON:-python}
$PYTHON -m pytest -q -p no:cacheprovider -rs solutions/ch16/test_vessels.py | tail -2
copy=$(mktemp -d)
cp results/report/*.csv "$copy"
sed -i 's/^Guillemot,/Guilemot,/' "$copy/status.csv"
REPORT_DIR="$copy" $PYTHON -m pytest -q -p no:cacheprovider solutions/ch16/test_vessels.py 2>&1 | grep -E "^E  |passed|failed" | head -3
rm -rf "$copy"
