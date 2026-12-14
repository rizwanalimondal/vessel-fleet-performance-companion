#!/bin/sh
# Exercise 17.2: the rule power_zero as Chapter 6 wrote it, MV Razorbill reloaded and scored, then the fix restored.
# In a Git repository the first step is `git show <commit>:scripts/quality.py`; here the old line is written back.
set -e
PYTHON=${PYTHON:-python}
export PYTHONPATH=scripts
cp scripts/quality.py /tmp/quality_fixed.py
$PYTHON - <<'PY'
from pathlib import Path
path = Path("scripts/quality.py")
text = path.read_text()
fixed = '''    # "yes" in the particulars file, True in the database
    meter = t["shaft_power_meter"].astype(str).str.lower().isin(["yes", "true"])
    return sea_day(t) & meter & (t["shaft_power_kw"] == 0)'''
original = '''    return sea_day(t) & (t["shaft_power_meter"] == "yes") & (t["shaft_power_kw"] == 0)'''
assert fixed in text
path.write_text(text.replace(fixed, original))
PY
$PYTHON scripts/onboard.py | tail -9
$PYTHON scripts/score_flags.py | tail -1
cp /tmp/quality_fixed.py scripts/quality.py
$PYTHON scripts/onboard.py > /dev/null
$PYTHON scripts/score_flags.py | tail -1
