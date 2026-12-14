"""Exercise 7.3: the view of Listing 7.3 without QUALIFY and EXCLUDE."""
import duckdb

COLUMNS = """report_id, revision, received_utc, vessel, report_type, report_utc, report_smt,
    utc_offset_h, voyage_id, from_port, to_port, eu_scope_pct, condition, lat, lon, course_deg,
    draft_fwd_m, draft_aft_m, cargo_mt, steaming_hours, distance_og_nm, distance_tw_nm,
    speed_og_kn, speed_tw_kn, rpm, shaft_power_kw, me_foc_mt, ae_foc_mt, blr_foc_mt, me_fuel,
    ae_fuel, lcv_mj_kg, wind_bf_rep, wind_kn_rep, wind_rel_dir_deg, wave_m_rep, sea_temp_c,
    water_depth_m, rob_mt, remarks"""

con = duckdb.connect("data/fleet.duckdb", read_only=True)
portable = f"""
    SELECT {COLUMNS}
    FROM (
        SELECT {COLUMNS},
               row_number() OVER (PARTITION BY vessel, report_utc
                                  ORDER BY CASE WHEN received_utc IS NULL THEN 1 ELSE 0 END,
                                           received_utc DESC) AS time_rank
        FROM (
            SELECT {COLUMNS},
                   row_number() OVER (PARTITION BY report_id
                                      ORDER BY revision DESC,
                                               CASE WHEN received_utc IS NULL THEN 1 ELSE 0 END,
                                               received_utc DESC) AS revision_rank
            FROM reports_received
        ) AS latest
        WHERE revision_rank = 1
    ) AS ranked
    WHERE time_rank = 1"""
rows = con.execute(f"SELECT count(*) FROM ({portable}) AS p").fetchall()[0][0]
only_view = con.execute(f"SELECT count(*) FROM (SELECT * FROM reports EXCEPT ALL {portable}) AS d").fetchall()[0][0]
only_new = con.execute(f"SELECT count(*) FROM ({portable} EXCEPT ALL SELECT * FROM reports) AS d").fetchall()[0][0]
print(f"{rows} rows; {only_view} only in the view, {only_new} only in the rewritten query")
con.close()
