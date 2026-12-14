import sys

import pandas as pd

reports = pd.read_csv("data/work/reports.csv", parse_dates=["report_utc"])
noon = reports[reports["report_type"] == "NOON"].sort_values("report_utc")
summary = noon.groupby("vessel").agg(last_report=("report_utc", "max"),
                                     me_foc_7d=("me_foc_mt", lambda s: s.tail(7).mean()))
summary["updated"] = sys.argv[1]
summary.round(1).to_csv("results/summary.csv")
