"""MV Razorbill joins the fleet: its abstract read, checked and loaded, and its reports flagged (Chapter 17)."""
import duckdb
import pandas as pd

from abstract import add_ports, read_abstract
from quality import flag_table, prepare

ABSTRACT = "data/raw/fleet/raw/razorbill_legacy_abstract.txt"
FIRST_ORIGIN = "Corpus Christi"         # from the charter party: the abstract opens at sea
OPEN_VOYAGES = {"RAZ-068": "Gdansk"}    # from the departure message of the voyage in progress


def main():
    reports = read_abstract(ABSTRACT, "Razorbill")
    reports = add_ports(reports, pd.read_csv("data/raw/fleet/ports.csv"), FIRST_ORIGIN, OPEN_VOYAGES)
    print(len(reports), "reports from", reports["report_utc"].min(), "to", reports["report_utc"].max())
    print(reports.groupby("eu_scope_pct").size().to_string())

    with duckdb.connect("data/fleet.duckdb") as con:
        columns = con.sql("DESCRIBE reports_received").df()["column_name"].tolist()
        new = reports.assign(revision=1, received_utc=reports["report_utc"]).reindex(columns=columns)
        con.begin()
        con.sql("DELETE FROM flags WHERE report_id LIKE 'RAZ%'")
        con.sql("DELETE FROM reports_received WHERE vessel = 'Razorbill'")
        first = con.execute("SELECT max(receipt_id) + 1 FROM reports_received").fetchall()[0][0]
        new["receipt_id"] = range(first, first + len(new))
        con.sql("INSERT INTO reports_received BY NAME SELECT * FROM new")

        ships = con.sql("SELECT * FROM ships").df()
        bunkers = con.sql("SELECT * FROM bunkers WHERE vessel = 'Razorbill'").df()
        stored = con.sql("SELECT * FROM reports WHERE vessel = 'Razorbill'").df()
        new_flags = flag_table(prepare(stored, ships, bunkers))
        con.sql("INSERT INTO flags BY NAME SELECT * FROM new_flags")
        con.commit()
    print(new_flags.groupby(["action", "rule"]).size().to_string())


if __name__ == "__main__":
    main()
