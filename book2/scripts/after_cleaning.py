"""MV Razorbill's calm days since the cleaning, month by month: what lies behind an apparent improvement."""
from hull_monthly import calm_sea_days

days = calm_sea_days("Razorbill")
after = days[(days["report_utc"] > "2025-11-19") & (days["report_utc"] < "2026-07-01")]
months = after.groupby(after["report_utc"].dt.to_period("M")).agg(
    days=("speed_loss_pct", "size"), speed_loss_pct=("speed_loss_pct", "mean"),
    laden_share=("condition", lambda c: (c == "LADEN").mean()), head_wind_kn=("wind_head_kn", "mean"))
print(months.round(2).to_string())
