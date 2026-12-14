"""Exercise 17.5: the period behind each ship's 2025 figures, and the CII marked partial where it is short."""
import duckdb
import pandas as pd

YEAR_START, YEAR_END = pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31")
table = pd.read_csv("results/regulatory_2025.csv").set_index("vessel")
with duckdb.connect("data/fleet.duckdb", read_only=True) as con:
    spans = con.sql("""SELECT vessel, CAST(min(report_utc) AS DATE) AS data_from, CAST(max(report_utc) AS DATE) AS data_to
                       FROM fuel_use WHERE year = 2025 GROUP BY vessel""").df().set_index("vessel")
table = table.drop(columns=["data_from", "data_to", "cii_shown", "cii_partial"], errors="ignore").join(spans)
covered = (pd.to_datetime(table["data_from"]) <= YEAR_START + pd.Timedelta(days=1)) & (
    pd.to_datetime(table["data_to"]) >= YEAR_END - pd.Timedelta(days=1))
table["cii_shown"] = [f"{a:.2f} {r}" if full else f"{a:.2f} ({r}), partial: {f:%d %b} to {t:%d %b} only"
                      for a, r, full, f, t in zip(table["attained"], table["rating"], covered,
                                                  pd.to_datetime(table["data_from"]), pd.to_datetime(table["data_to"]))]
table["cii_partial"] = ~covered
table.to_csv("results/regulatory_2025.csv", date_format="%Y-%m-%d")
print(table[["data_from", "data_to", "cii_partial", "cii_shown"]].to_string())
