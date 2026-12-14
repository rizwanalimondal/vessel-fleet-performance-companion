"""Exercise 3.5: main engine consumption estimated from the tank change where it was not reported."""
import pandas as pd

from balance import balance

days = balance()
fulmar = days[(days["vessel"] == "Fulmar") & (days["report_utc"].dt.year == 2024)].copy()
fulmar["estimated"] = fulmar["me_foc_mt"].isna()
fulmar["me_estimated"] = fulmar["me_foc_mt"].where(
    ~fulmar["estimated"], fulmar["tank_change_mt"] - fulmar["ae_foc_mt"] - fulmar["blr_foc_mt"])

clean = pd.read_csv("data/truth/noon_reports_clean.csv", parse_dates=["report_utc"])
check = fulmar[fulmar["estimated"]].merge(clean[["vessel", "report_utc", "me_foc_mt"]],
                                          on=["vessel", "report_utc"], suffixes=("", "_true"))
check["error_mt"] = check["me_estimated"] - check["me_foc_mt_true"]
print(check[["report_utc", "me_estimated", "me_foc_mt_true", "error_mt"]].to_string(index=False, float_format="%.2f"))
print(f"Largest error: {check['error_mt'].abs().max():.2f} t")
