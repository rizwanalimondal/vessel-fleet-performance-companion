"""Exercise 3.6: the gap on each bunkering day against the delivery's shortfall in the truth file."""
import pandas as pd

from balance import balance

days = balance()
truth = pd.read_csv("data/truth/bunker_log_truth.csv", parse_dates=["stem_date"])
stems = days[days["bunkered_mt"] > 0].merge(truth[["vessel", "stem_date", "_received", "_note"]],
                                            on=["vessel", "stem_date"])
stems["shortfall_mt"] = stems["bdn_qty_mt"] - stems["_received"]
stems["difference_mt"] = stems["gap_mt"] - stems["shortfall_mt"]
print(stems[["vessel", "stem_date", "bdn_qty_mt", "_received", "shortfall_mt", "gap_mt", "difference_mt"]]
      .to_string(index=False, float_format="%.2f"))
odd = stems[stems["difference_mt"].abs() > 0.5]
print(f"{len(odd)} of {len(stems)} bunkering days differ by more than 0.5 t")
print(odd[["vessel", "stem_date", "gap_mt", "shortfall_mt", "consumed_mt", "_note"]].to_string(index=False, float_format="%.2f"))
