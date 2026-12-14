"""Build data/public/eu_mrv_2025_anon.csv from the public EU MRV publication for reporting year 2025.

Source workbook (public EMSA THETIS-MRV 'Publication of information', v17, 22 July 2026) lives outside the
repository. Ship names, IMO numbers, companies and verifiers are removed, because the book checks the
figures and has no reason to single out named ships. Values are kept exactly as published, including junk entries.
"""
import csv
import hashlib
import os
import sys
from pathlib import Path

import openpyxl

SALT = os.environ.get("MRV_SALT", "")   # the published file used a salt that is not published
SRC = Path(sys.argv[1])          # the downloaded workbook, "2025-v17-22072026-EU MRV Publication of information.xlsx"
KEEP_TYPES = {"Bulk carrier", "Oil tanker", "Container ship"}
COLS = {
    "ship_type": "Ship type",
    "technical_efficiency": "Technical efficiency",
    "fuel_t": "Total fuel consumption [m tonnes]",
    "co2_t": "Total CO₂ emissions [m tonnes]",
    "hours_at_sea": "Time spent at sea [hours]",
    "kg_fuel_per_nm": "Fuel consumption per distance [kg / n mile]",
}
PREFIXES = {
    "kg_fuel_per_nm_laden": "Fuel consumption per distance on laden",
    "g_fuel_per_tonne_nm": "Fuel consumption per transport work (mass)",
    "co2_intra_eu_t": "CO₂ emissions from all voyages between",
    "co2_departing_eu_t": "CO₂ emissions from all voyages which de",
    "co2_to_eu_t": "CO₂ emissions from all voyages to ports",
    "co2_at_berth_t": "CO₂ emissions which occurred within por",
}


def main():
    wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
    ws = wb["2025 Full ERs"]
    it = ws.iter_rows(values_only=True)
    next(it); next(it)
    head = list(next(it))
    find = {}
    for k, name in COLS.items():
        hits = [i for i, h in enumerate(head) if h and str(h).startswith(name[:38])]
        assert hits, name
        find[k] = hits[0]
    for k, pre in PREFIXES.items():
        hits = [i for i, h in enumerate(head) if h and str(h).startswith(pre)]
        assert hits, pre
        find[k] = hits[0]
    # two 'within port' columns: berth/port-of-call emissions, the first is kept
    imo = head.index("IMO Number")
    rows = []
    for r in it:
        if r[find["ship_type"]] not in KEEP_TYPES:
            continue
        key = hashlib.sha256((SALT + str(r[imo])).encode()).hexdigest()[:8]
        rows.append({"ship_id": key, **{k: r[i] for k, i in find.items()}})
    rows.sort(key=lambda x: x["ship_id"])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("eu_mrv_2025_anon.csv")
    with open(out, "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "ships written")
    print({t: sum(1 for x in rows if x["ship_type"] == t) for t in KEEP_TYPES})
    print({k: str(head[i])[:70] for k, i in find.items()})


if __name__ == "__main__":
    main()
