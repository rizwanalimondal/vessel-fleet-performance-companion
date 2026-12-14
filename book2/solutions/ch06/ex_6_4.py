"""Exercise 6.4: the rule 'missing' split into one rule per column, and its effect on usable sea days."""
import pandas as pd

import quality
from common import prepared

NEEDED = {"speed_tw_kn", "shaft_power_kw", "draft_fwd_m", "draft_aft_m", "condition"}


def one_column(column):
    return lambda t: quality.sea_day(t) & t[column].isna()


def usable(rules):
    quality.RULES = rules
    flags = quality.flag_table(table)
    blocks = flags["columns"].str.split().map(lambda columns: bool(NEEDED & set(columns)))
    blocked = set(flags.loc[(flags["action"] == "exclude") & blocks, "report_id"])
    sea = table[table["report_type"] == "NOON"]
    return sea[~sea["report_id"].isin(blocked)].groupby("vessel").size()


table = prepared()
combined = list(quality.RULES)
split = [rule for rule in combined if rule[0] != "missing"] + [
    (f"missing_{column}", one_column(column), "exclude", column)
    for column in ["rpm", "speed_tw_kn", "me_foc_mt"]]
result = pd.DataFrame({"one_rule": usable(combined), "three_rules": usable(split)})
result["gained"] = result["three_rules"] - result["one_rule"]
print(result.to_string())
