import pandas as pd

flags = pd.read_csv("data/clean/flags_fleet.csv")
errors = pd.read_csv("data/truth/fleet/injected_errors.csv")
errors = errors[(errors["vessel"] != "Razorbill") & (errors["error_type"] != "duplicate_report")]

flagged = set(flags["report_id"])
errors["caught"] = errors["report_id"].isin(flagged)
print(errors.groupby("error_type")["caught"].agg(["size", "sum"]))
print(errors["caught"].sum(), "of", len(errors))

innocent = flags[~flags["report_id"].isin(errors["report_id"])]
print(innocent.groupby("rule").size())
print(innocent.merge(pd.read_csv("data/clean/reports_fleet.csv")[["report_id", "vessel"]],
                     on="report_id").groupby(["rule", "vessel"]).size())
