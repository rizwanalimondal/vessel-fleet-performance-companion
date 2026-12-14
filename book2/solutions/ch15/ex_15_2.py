"""Exercise 15.2: flagged fuel balances of 2025 within EU scope, and what each could change."""
import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)
flagged = con.sql("""
    SELECT f.rule, r.vessel, r.report_id, CAST(r.report_utc AS DATE) AS day, r.report_type,
           r.eu_scope_pct AS scope_pct, round(b.gap_mt, 1) AS gap_t, round(b.bunkered_mt, 0) AS bunkered_t,
           round(abs(b.gap_mt) * r.eu_scope_pct / 100, 1) AS in_scope_effect_t
    FROM flags AS f
    JOIN reports AS r USING (report_id)
    JOIN fuel_balance AS b USING (report_id)
    WHERE f.rule IN ('fuel_gap', 'rob_step', 'bunker_gap') AND year(r.report_utc) = 2025 AND r.eu_scope_pct > 0
    ORDER BY f.rule, r.vessel, r.report_utc""").df()
print(flagged.to_string(index=False))
in_scope = con.sql("""SELECT vessel, round(sum(mass_t * scope), 1) AS in_scope_t FROM fuel_use
                      WHERE year = 2025 GROUP BY vessel""").df().set_index("vessel")["in_scope_t"]
summary = flagged[flagged["rule"] != "rob_step"].groupby("vessel")["in_scope_effect_t"].sum().to_frame()
summary["in_scope_t"] = in_scope
summary["share_pct"] = (100 * summary["in_scope_effect_t"] / summary["in_scope_t"]).round(2)
print(summary.to_string())

# how the fuel table already treats the reports flagged fuel_gap
print(con.sql("""SELECT u.report_id, u.source, round(u.mass_t, 2) AS me_mass_t, r.me_foc_mt AS reported_t
                 FROM fuel_use AS u JOIN reports AS r USING (report_id)
                 WHERE u.consumer = 'ME' AND u.report_id IN $ids ORDER BY u.report_id""",
              params={"ids": list(flagged.loc[flagged["rule"] == "fuel_gap", "report_id"])}).df().to_string(index=False))
