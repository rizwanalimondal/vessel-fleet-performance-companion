"""The fuel balance of Section 3.10 for every ship and year (Exercises 3.4 to 3.6)."""
import pandas as pd


def balance():
    reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
    bunkers = pd.read_csv("data/raw/bunker_log.csv", parse_dates=["stem_date"])
    reports = reports.drop_duplicates(subset=["vessel", "report_utc"]).sort_values(["vessel", "report_utc"])
    reports = reports.assign(report_date=reports["report_utc"].dt.normalize())
    reports = reports.merge(bunkers[["vessel", "stem_date", "bdn_qty_mt"]],
                            left_on=["vessel", "report_date"], right_on=["vessel", "stem_date"],
                            how="left", validate="many_to_one")
    reports["bunkered_mt"] = reports["bdn_qty_mt"].fillna(0)
    reports["consumed_mt"] = reports["me_foc_mt"] + reports["ae_foc_mt"] + reports["blr_foc_mt"]
    previous_rob = reports.groupby("vessel")["rob_mt"].shift(1)
    reports["tank_change_mt"] = previous_rob + reports["bunkered_mt"] - reports["rob_mt"]
    reports["gap_mt"] = reports["tank_change_mt"] - reports["consumed_mt"]
    return reports
