"""Exercise 6.1: draught_spike with a threshold of 0.15 m against 0.2 m."""
import pandas as pd

from common import injected, prepared
from quality import sea_day

table = prepared()
transposed = set(injected("draft_digits_transposed")["report_id"])
all_errors = set(injected()["report_id"])


def draught_spike(t, threshold):
    hit = pd.Series(False, index=t.index)
    for column in ["draft_fwd_m", "draft_aft_m"]:
        before = t.groupby("vessel")[column].shift(1)
        after = t.groupby("vessel")[column].shift(-1)
        hit |= ((t[column] - (before + after) / 2).abs() > threshold) & ((before - after).abs() <= 0.1)
    return sea_day(t) & hit


for threshold in [0.2, 0.15]:
    flagged = set(table.loc[draught_spike(table, threshold), "report_id"])
    print(f"threshold {threshold} m: {len(flagged & transposed)} of {len(transposed)} transpositions, "
          f"{len(flagged - all_errors)} reports without an injected error")
missed = injected("draft_digits_transposed").merge(table, on="report_id")
missed = missed[~missed["report_id"].isin(table.loc[draught_spike(table, 0.15), "report_id"])]
for _, row in missed.iterrows():
    print(f"  {row['report_id']}: {row['column']} reported {row[row['column']]}, true {row['original_value']}")
