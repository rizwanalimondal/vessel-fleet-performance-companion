"""Exercise 8.2: monthly mean and median of daily consumption, with and without flagged reports."""
import duckdb
import pandas as pd

con = duckdb.connect("data/fleet.duckdb", read_only=True)
days = con.sql("""
    SELECT r.report_id, r.vessel, date_trunc('month', r.report_utc) AS month,
           r.me_foc_mt / r.steaming_hours * 24 AS fuel_t_day,
           EXISTS (SELECT 1 FROM flags AS f WHERE f.report_id = r.report_id) AS flagged
    FROM reports AS r
    WHERE r.report_type = 'NOON' AND r.steaming_hours >= 23 AND r.me_foc_mt IS NOT NULL
""").df()

keys = ["vessel", "month"]
every = days.groupby(keys)["fuel_t_day"].agg(["size", "mean", "median"])
clean = days[~days["flagged"]].groupby(keys)["fuel_t_day"].agg(["size", "mean", "median"]).add_suffix("_clean")
table = every.join(clean)
table["mean_shift"] = table["mean"] - table["mean_clean"]
table["median_shift"] = table["median"] - table["median_clean"]
table["mean_shift_pct"] = table["mean_shift"] / table["mean_clean"] * 100
print((table["mean_shift"].abs() > 0.05).sum(), "of", len(table), "ship-months change by more than 0.05 t/day")
print(table["median_shift"].abs().describe()[["mean", "max"]].round(3).to_string())
worst = table.reindex(table["mean_shift"].abs().sort_values(ascending=False).index).head(3)
print(worst[["size", "size_clean", "mean", "mean_clean", "median", "median_clean", "mean_shift_pct"]]
      .round(2).to_string())

vessel, month = worst.index[0]
cause = days[(days["vessel"] == vessel) & (days["month"] == month) & days["flagged"]]
rules = con.execute("SELECT report_id, rule FROM flags").df()
print(cause.merge(rules, on="report_id")[["report_id", "fuel_t_day", "rule"]].round(2).to_string(index=False))
largest = table["median_shift"].abs().idxmax()
print("largest change of a median:", largest[0], f"{largest[1]:%Y-%m},",
      table.loc[largest, ["size", "size_clean", "median", "median_clean"]].round(2).to_dict())
