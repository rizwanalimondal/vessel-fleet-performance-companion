"""The prepared table of Chapter 6 and the injected errors, for the solutions."""
import pandas as pd

from quality import prepare


def prepared():
    reports = pd.read_csv("data/raw/fleet/noon_reports_fleet.csv",
                          parse_dates=["report_utc", "report_smt", "received_utc"])
    reports = reports.sort_values(["report_id", "revision", "received_utc"])
    reports = reports.drop_duplicates(subset="report_id", keep="last")
    reports = reports.drop_duplicates(subset=["vessel", "report_utc"], keep="last")
    ships = pd.read_csv("data/raw/fleet/vessel_particulars_fleet.csv")
    bunkers = pd.read_csv("data/raw/fleet/bunker_log_fleet.csv", parse_dates=["stem_date"])
    return prepare(reports, ships, bunkers)


def injected(error_type=None):
    errors = pd.read_csv("data/truth/fleet/injected_errors.csv")
    errors = errors[(errors["vessel"] != "Razorbill") & (errors["error_type"] != "duplicate_report")]
    return errors if error_type is None else errors[errors["error_type"] == error_type]
