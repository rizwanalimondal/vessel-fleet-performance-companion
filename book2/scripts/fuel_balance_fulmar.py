import pandas as pd
import matplotlib.pyplot as plt

reports = pd.read_csv("data/raw/noon_reports.csv", parse_dates=["report_utc"])
bunkers = pd.read_csv("data/raw/bunker_log.csv", parse_dates=["stem_date"])

ship = reports[reports["vessel"] == "Fulmar"]
ship = ship.drop_duplicates(subset=["vessel", "report_utc"]).sort_values("report_utc")
ship = ship.assign(report_date=ship["report_utc"].dt.normalize())

stems = bunkers.loc[bunkers["vessel"] == "Fulmar", ["stem_date", "bdn_qty_mt"]]
ship = ship.merge(stems, left_on="report_date", right_on="stem_date",
                  how="left", validate="many_to_one")

ship["bunkered_mt"] = ship["bdn_qty_mt"].fillna(0)
ship["consumed_mt"] = ship["me_foc_mt"] + ship["ae_foc_mt"] + ship["blr_foc_mt"]
ship["tank_change_mt"] = ship["rob_mt"].shift(1) + ship["bunkered_mt"] - ship["rob_mt"]
ship["gap_mt"] = ship["tank_change_mt"] - ship["consumed_mt"]

year = ship[ship["report_utc"].dt.year == 2024]
open_days = year[year["gap_mt"].isna()]
print(open_days[["report_utc", "me_foc_mt", "ae_foc_mt", "blr_foc_mt", "tank_change_mt"]])

closed = year.dropna(subset=["gap_mt"])
gap = closed["gap_mt"].sum()
share = gap / closed["consumed_mt"].sum() * 100
print(f"{len(closed)} days balanced: gap {gap:.1f} t, {share:.2f} per cent of consumption")

bunker_day = closed["bunkered_mt"] > 0
print(closed.loc[bunker_day, ["report_date", "bunkered_mt", "gap_mt"]])
print(f"Gap on the other days: {closed.loc[~bunker_day, 'gap_mt'].sum():.1f} t")

columns = ["consumed_mt", "tank_change_mt", "gap_mt"]
monthly = closed.groupby(closed["report_utc"].dt.month)[columns].sum().round(1)
monthly.to_csv("results/fulmar_balance_2024_monthly.csv")
fig, ax = plt.subplots(figsize=(7, 3))
ax.plot(closed["report_utc"], closed["gap_mt"].cumsum(), color="black", linewidth=1)
ax.axhline(0, color="grey", linewidth=0.5)
ax.set_ylabel("Cumulative gap (t)")
ax.set_title("MV Fulmar, 2024: tank change minus reported consumption")
fig.tight_layout()
fig.savefig("results/fulmar_gap_2024.png", dpi=150)

clean = pd.read_csv("data/truth/noon_reports_clean.csv", parse_dates=["report_utc"])
truth = clean[(clean["vessel"] == "Fulmar") & (clean["report_utc"].dt.year == 2024)]
print(truth.loc[truth["report_utc"].isin(open_days["report_utc"]), ["report_utc", "me_foc_mt"]])

true_consumed = (truth["me_foc_mt"] + truth["ae_foc_mt"] + truth["blr_foc_mt"]).sum()
true_gap = year["tank_change_mt"].sum() - true_consumed
print(f"True gap for the year at delivery-note quantities: {true_gap:.1f} t")
