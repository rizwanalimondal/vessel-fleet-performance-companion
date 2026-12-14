"""MT Tern's 2026 workbook with the empty Shaft kW column removed from April (Chapter 13 case)."""
import sys
import openpyxl

wb = openpyxl.load_workbook(sys.argv[1])
for name in ["Apr 2026", "May 2026", "Jun 2026"]:
    ws = wb[name]
    for rng in list(ws.merged_cells.ranges):
        ws.unmerge_cells(str(rng))
    ws.delete_cols(20)
wb.save(sys.argv[2])
