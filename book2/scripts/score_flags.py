"""MV Razorbill's flags against the errors injected into its abstract."""
import duckdb
import pandas as pd

injected = pd.read_csv("data/truth/fleet/injected_errors.csv")
injected = injected[(injected["vessel"] == "Razorbill") & (injected["error_type"] != "duplicate_report")]
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    flags = con.sql("SELECT report_id, string_agg(rule, ', ') AS rules FROM flags "
                    "WHERE report_id LIKE 'RAZ%' GROUP BY report_id").df()
scored = injected.merge(flags, on="report_id", how="left")
print(scored[["report_id", "error_type", "rules"]].sort_values("report_id").to_string(index=False))
print(scored["rules"].notna().sum(), "of", len(scored), "injected errors flagged;",
      len(set(flags["report_id"]) - set(injected["report_id"])), "flagged reports without an injected error")
