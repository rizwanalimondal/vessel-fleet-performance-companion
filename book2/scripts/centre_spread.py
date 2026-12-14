import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)
days = con.sql("""
    SELECT r.report_id, r.vessel, r.me_foc_mt / r.steaming_hours * 24 AS fuel_t_day,
           EXISTS (SELECT 1 FROM flags AS f WHERE f.report_id = r.report_id) AS flagged
    FROM reports AS r
    WHERE r.report_type = 'NOON' AND r.steaming_hours >= 23 AND r.me_foc_mt IS NOT NULL
""").df()


def summary(fuel):
    quartiles = fuel.quantile([0.25, 0.5, 0.75])
    return {"mean": fuel.mean(), "median": quartiles[0.5],
            "std": fuel.std(), "iqr": quartiles[0.75] - quartiles[0.25],
            "mad": (fuel - quartiles[0.5]).abs().median()}


ship = days[days["vessel"] == "Shearwater"]
for label, fuel in [("all days", ship["fuel_t_day"]),
                    ("unflagged", ship.loc[~ship["flagged"], "fuel_t_day"])]:
    print(f"{label:10}", {name: round(float(value), 2) for name, value in summary(fuel).items()})

clean = days[~days["flagged"]]
table = clean.groupby("vessel")["fuel_t_day"].describe(percentiles=[0.05, 0.5, 0.95])
print(table[["count", "5%", "50%", "95%", "std"]].round(1))
