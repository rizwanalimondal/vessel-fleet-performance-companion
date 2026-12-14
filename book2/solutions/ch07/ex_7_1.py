"""Exercise 7.1: a second row for MV Shearwater in the table of ships."""
import duckdb

con = duckdb.connect("data/fleet.duckdb")
attempts = {
    "same name": "INSERT INTO ships VALUES ('Shearwater', 'MV', '9999999', 'Bulk carrier', 82000, true)",
    "same IMO number, new name": """INSERT INTO ships
        SELECT 'Shearwater II', prefix, imo, ship_type, dwt, shaft_power_meter
        FROM ships WHERE vessel = 'Shearwater'""",
}
for name, statement in attempts.items():
    try:
        con.execute(statement)
        print(f"{name}: accepted")
    except duckdb.ConstraintException as error:
        print(f"{name}: {error}")
print(con.execute("SELECT count(*) FROM ships").fetchall()[0][0], "ships")
con.close()
