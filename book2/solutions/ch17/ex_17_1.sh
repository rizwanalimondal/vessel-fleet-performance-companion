#!/bin/sh
# Exercise 17.1: the steps of Table 17.1 in order, on a copy of the project folder holding the database of Chapter 16.
set -e
PYTHON=${PYTHON:-python}
export PYTHONPATH=scripts
$PYTHON -m pytest -q -p no:cacheprovider tests/test_abstract.py tests/test_rules.py | tail -1
for step in onboard score_flags hidden_event fuel_table fleet_2025 report_tables after_cleaning score_capstone; do
    echo "--- $step"
    $PYTHON -W error scripts/$step.py
done
grep Razorbill results/report/status.csv | cut -d, -f2-4
