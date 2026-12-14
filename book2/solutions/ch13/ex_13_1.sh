#!/bin/sh
# Exercise 13.1: a repository for the companion project of Chapter 13, with the chapter's three commits.
# Run from a copy of the project folder; the identity is given on the command line so that no
# global setting is changed.
set -e
git() { command git -c user.name="Analyst" -c user.email="analyst@example.com" "$@"; }
printf 'data/\nresults/\n.venv/\n__pycache__/\n*.pyc\n' > .gitignore
git init -q -b main
git add .gitignore scripts/units.py scripts/parsers.py scripts/quality.py scripts/run_quality.py \
    scripts/plots.py scripts/calm_days.py scripts/uncertainty.py scripts/weather.py \
    scripts/hullmodel.py scripts/alarms.py scripts/monitor.py
git commit -q -m "Modules from Chapters 4 to 11"
git status --short
git add scripts/workbooks.py scripts/template_change.py
git commit -q -m "Read the monthly workbooks and check their headings first"
git add pytest.ini tests scripts/passage.py scripts/assistant_draft.py
git commit -q -m "Test suite: units, parsers, rules, uncertainty, workbooks, passage"
echo "--- log"
git log --oneline | cut -c9-
echo "--- status after the three commits"
git status --short
echo "--- files tracked under data/: $(git ls-files data | wc -l)"
echo "--- is data/ ignored?"
git check-ignore -v data/raw/fleet/noon_reports_fleet.csv
