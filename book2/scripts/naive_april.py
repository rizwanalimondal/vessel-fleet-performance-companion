"""The two-line batch file, run every morning of April 2026 with its exit codes ignored."""
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

from delivery import april, deliver

for folder in ["data/incoming", "data/work", "results"]:
    shutil.rmtree(folder, ignore_errors=True)
    Path(folder).mkdir(parents=True)

rows = []
for day in april():
    deliver(day)
    codes = [subprocess.run([sys.executable, f"scripts/{step}.py", str(day)], capture_output=True).returncode
             for step in ["ingest_today", "summary"]]
    shown = pd.read_csv("results/summary.csv")
    rows.append({"run": str(day), "exit_codes": codes, "updated": shown["updated"].iloc[0],
                 "latest_report": shown["last_report"].max()})
print(pd.DataFrame(rows).set_index("run").loc["2026-04-12":"2026-04-24"].to_string())

stored = len(pd.read_csv("data/work/reports.csv"))
received = sum(len(pd.read_csv(path)) for path in Path("data/raw/portal_daily").glob("*.csv")
               if path.stem < "fleet_2026-04-30")
print(f"{stored} of the {received} reports received from 1 to 29 April were stored")
