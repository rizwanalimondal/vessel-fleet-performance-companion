"""The latest revision of every report in the version 2 file, as in Chapter 4."""
import pandas as pd


def latest_reports():
    reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                          parse_dates=["report_utc", "report_smt", "received_utc"])
    reports = reports.sort_values(["report_id", "revision"]).drop_duplicates(subset="report_id", keep="last")
    return reports.sort_values(["vessel", "report_utc"])
