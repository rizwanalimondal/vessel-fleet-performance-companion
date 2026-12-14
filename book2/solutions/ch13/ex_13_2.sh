#!/bin/sh
# Exercise 13.2: the test suite, a deliberate change to a position, and its restoration.
# Run in the repository made by ex_13_1.sh.
PYTHON=${PYTHON:-python}
$PYTHON -m pytest -q -p no:cacheprovider | tail -1
sed -i 's/"me_foc_mt": 20/"me_foc_mt": 19/' scripts/workbooks.py
git diff --stat
$PYTHON -m pytest -q -p no:cacheprovider tests/test_workbooks.py 2>&1 | grep -E "^(FAILED|E  )|passed|failed" | head -12
git restore scripts/workbooks.py
git status --short
$PYTHON -m pytest -q -p no:cacheprovider | tail -1
