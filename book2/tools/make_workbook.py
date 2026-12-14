"""Build the MV Fulmar fuel balance workbook used in Chapter 3 (not a listing)."""
import sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font

raw = sys.argv[1]
out = sys.argv[2]
n = pd.read_csv(f"{raw}/noon_reports.csv", parse_dates=["report_utc"])
b = pd.read_csv(f"{raw}/bunker_log.csv", parse_dates=["stem_date"])
f = n[(n.vessel == "Fulmar") & (n.report_utc >= "2023-12-31") & (n.report_utc < "2025-01-01")]
f = f.reset_index(drop=True)
bunk = {}
for _, x in b[(b.vessel == "Fulmar") & (b.stem_date.dt.year == 2024)].iterrows():
    i = f.index[f.report_utc.dt.normalize() >= x.stem_date][0]
    bunk[i] = bunk.get(i, 0) + x.bdn_qty_mt

wb = Workbook()
ws = wb.active
ws.title = "2024"
ws["A1"] = "MV Fulmar: fuel balance 2024"
ws["A1"].font = Font(bold=True)
heads = ["Date", "Report", "ROB (t)", "ME (t)", "AE (t)", "Boiler (t)", "Bunkers (t)",
         "Consumed (t)", "Tank change (t)", "Gap (t)"]
for j, h in enumerate(heads, 1):
    ws.cell(3, j, h).font = Font(bold=True)
for i, r in f.iterrows():
    row = 4 + i
    ws.cell(row, 1, r.report_utc.date()).number_format = "dd-mmm-yy"
    ws.cell(row, 2, r.report_type)
    ws.cell(row, 3, float(r.rob_mt))
    if i == 0:
        continue
    for j, c in ((4, "me_foc_mt"), (5, "ae_foc_mt"), (6, "blr_foc_mt")):
        if pd.notna(r[c]):
            ws.cell(row, j, float(r[c]))
    if i in bunk:
        ws.cell(row, 7, float(bunk[i]))
    ws.cell(row, 8, f"=D{row}+E{row}+F{row}")
    ws.cell(row, 9, f"=C{row - 1}+G{row}-C{row}")
    ws.cell(row, 10, f"=I{row}-H{row}")
last = 3 + len(f)
tot = last + 2
ws.cell(tot, 1, "Total").font = Font(bold=True)
for j, col in ((7, "G"), (8, "H"), (9, "I"), (10, "J")):
    ws.cell(tot, j, f"=SUM({col}5:{col}{last})").font = Font(bold=True)
ws.cell(tot + 1, 1, "Gap as % of consumption")
ws.cell(tot + 1, 10, f"=J{tot}/H{tot}*100")
ws.column_dimensions["A"].width = 11
wb.properties.creator = "Technical department"
wb.save(out)
print(len(f), last, tot)
