#!/bin/sh
# Exercise 14.2: the tests of Listings 14.4 and 14.9, then the same tests with JOIN in place of ANTI JOIN.
PYTHON=${PYTHON:-python}
$PYTHON -m pytest -q -p no:cacheprovider tests/test_pipeline.py tests/test_constants.py | tail -1
broken=$(mktemp -d)
cp scripts/*.py "$broken"
sed -i 's/ANTI JOIN received USING/JOIN received USING/' "$broken/pipeline.py"
grep -c "ANTI JOIN" "$broken/pipeline.py"
$PYTHON -m pytest -q -p no:cacheprovider -o pythonpath="$broken" tests/test_pipeline.py 2>&1 | grep -E "^(FAILED|E  )|passed|failed" | cut -c1-150
rm -rf "$broken"
