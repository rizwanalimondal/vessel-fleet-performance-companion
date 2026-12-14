#!/bin/sh
# Exercise 13.3: the first draft's failures in full, with the values it returned.
PYTHON=${PYTHON:-python}
$PYTHON -m pytest -p no:cacheprovider --runxfail tests/test_passage.py 2>&1 | grep -E "^E  |^FAILED" | cut -c1-140
