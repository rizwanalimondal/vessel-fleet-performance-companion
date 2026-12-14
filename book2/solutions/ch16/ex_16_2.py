"""Exercise 16.2: the values each card of the ship page should show, from status.csv and its companions."""
import pandas as pd

report = "results/report"
status = pd.read_csv(f"{report}/status.csv").set_index("vessel")
ships = pd.read_csv(f"{report}/ships.csv").set_index("vessel")
months = pd.read_csv(f"{report}/ship_month.csv", parse_dates=["month"])
run = pd.read_csv(f"{report}/run.csv").iloc[0]
for vessel in ["Skua", "Guillemot"]:
    s = status.loc[vessel]
    last = months[months["vessel"] == vessel].sort_values("month").iloc[-1]
    print(f"--- {ships.loc[vessel, 'name']}")
    print(f"status:        {s['status']}")
    print(f"decision:      {s['decision']}")
    print(f"trend card:    {s['trend_pts_month']} ({s['trend_low']} to {s['trend_high']}) points a month")
    print(f"data to:       {s['data_to']}, age {s['age_days']:.1f} days; as of {run['as_of']}")
    print(f"quality:       {s['excluded_pct']:.1f} per cent excluded, {s['queries_90d']} queries in 90 days")
    print(f"method:        {s['power_source']}, reference curve {s['reference_version']}")
    print(f"last month:    {last['month']:%b %Y}, {last['days']} calm days, mean {last['speed_loss_pct']:.2f} "
          f"({last['low']:.2f} to {last['high']:.2f})")
