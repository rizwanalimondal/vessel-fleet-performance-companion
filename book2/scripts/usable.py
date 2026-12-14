import pandas as pd

table = pd.read_csv("data/clean/reports_fleet.csv", parse_dates=["report_utc"])
flags = pd.read_csv("data/clean/flags_fleet.csv")

needed = {"speed_tw_kn", "shaft_power_kw", "draft_fwd_m", "draft_aft_m", "condition"}
blocks = flags["columns"].str.split().map(lambda columns: bool(needed & set(columns)))
blocked = set(flags.loc[(flags["action"] == "exclude") & blocks, "report_id"])

sea = table[table["report_type"] == "NOON"]
hull = sea[~sea["report_id"].isin(blocked)]
funnel = pd.DataFrame({"reports": table.groupby("vessel").size(),
                       "sea_days": sea.groupby("vessel").size(),
                       "usable": hull.groupby("vessel").size()})
funnel["excluded_pct"] = ((1 - funnel["usable"] / funnel["sea_days"]) * 100).round(1)
print(funnel)

queries = flags[flags["action"] == "query"].merge(table[["report_id", "vessel", "report_utc"]], on="report_id")
print(queries.sort_values("report_utc")[["vessel", "report_utc", "rule", "gap_mt"]].head(4))
