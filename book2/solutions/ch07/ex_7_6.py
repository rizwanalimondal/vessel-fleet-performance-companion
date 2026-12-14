"""Exercise 7.6: one passage's figures from a query with parameters."""
import duckdb

con = duckdb.connect("data/fleet.duckdb", read_only=True)
con.execute("""
    CREATE TEMP VIEW passages AS
    SELECT vessel, voyage_id, from_port, to_port,
           min(report_utc) AS departed, max(report_utc) AS arrived,
           count(*) AS reports,
           round(sum(distance_og_nm), 1) AS distance_nm,
           round(sum(me_foc_mt), 2) AS me_fuel_t
    FROM reports
    WHERE report_type IN ('DEPARTURE', 'NOON', 'ARRIVAL')
    GROUP BY vessel, voyage_id, from_port, to_port""")


def passage_report(vessel, voyage_id):
    """Return the figures of one ship's passages on one voyage as a DataFrame."""
    return con.execute("""
        SELECT * FROM passages
        WHERE vessel = ? AND voyage_id = ?
        ORDER BY departed""", [vessel, voyage_id]).df()


print(passage_report("Shearwater", "SHE-010").to_string(index=False))
print(len(passage_report("O'Brien", "OBR-001")), "rows for O'Brien")
print(len(passage_report("x' OR '1'='1", "y' OR '1'='1")), "rows for a name written to break the query")

vessel = "O'Brien"
try:
    con.execute(f"SELECT * FROM passages WHERE vessel = '{vessel}'")
except duckdb.ParserException as error:
    print("text pasted into the query:", str(error).splitlines()[0])
con.close()
