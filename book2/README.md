# Book 2: code, reference files and solutions

This folder holds the material of the second book of the series, *Vessel Performance Data Methods*: the code of its chapters, its tests, the reference files it builds, the files it adds to the dataset, and the solutions of Appendix F. It uses the data of version 2 (`data/fleet/`, `truth/fleet/`) and of version 1 (`data/`, `truth/`) without changing them.

| Path | What it holds |
| --- | --- |
| `scripts/` | The code of Chapters 1 to 17, in its final state after Chapter 17 |
| `tests/`, `pytest.ini` | The test suite of Chapters 13 to 17; `python -m pytest` runs it |
| `reference/` | Reference curves, regulatory constants, fuel properties, CII parameters, analyst notes and maintenance additions (Chapters 14 to 17) |
| `solutions/` | The solution scripts of Appendix F, one folder for each chapter |
| `data/` | Files the chapters need that the generator does not write (Appendix D, Table D.4) |
| `tools/` | The scripts that build those files |
| `requirements.txt` | The library versions the book was tested with, on Python 3.11 and 3.14 |
| `SHA256SUMS` | Fingerprints of every file in `data/` and `reference/` |

## Setting up the project of the book

The book works in a project folder, set up in Chapter 1 and laid out as in Appendix D, Section D.1. From a copy of this repository:

| Copy | To |
| --- | --- |
| the files and `raw_exports/` of `data/` | `data/raw/` |
| `data/fleet/` | `data/raw/fleet/` |
| `truth/` (its files) | `data/truth/` |
| `truth/fleet/` | `data/truth/fleet/` |
| `book2/data/fulmar_fuel_2024.xlsx`, `shearwater_voyage_log.csv`, `tern_2026_new_template.xlsx` | `data/raw/` |
| `book2/data/portal_daily/`, `book2/data/public/` | `data/raw/portal_daily/`, `data/raw/public/` |
| `book2/reference/`, `book2/tests/`, `book2/pytest.ini` | `reference/`, `tests/`, `pytest.ini` |
| `book2/scripts/`, `book2/solutions/` | `scripts/`, `solutions/` |

A reader who follows the book writes the scripts chapter by chapter and needs only the data; `scripts/` is there to compare with, and to run the solutions. `reference/` holds the files as they stand at the end of Chapter 17. A reader working through Chapter 14 builds `reference_curves.csv` with `tools/make_reference_v1.py` and `new_baseline.py`, as the chapter does.

Scripts are run from the project folder with `scripts` on Python's search path, and the solutions with their own folder as well, for example in PowerShell:

```text
$env:PYTHONPATH = "scripts;solutions\ch06"
python solutions\ch06\ex_6_1.py
```

Several scripts read `data/fleet.duckdb`, which `scripts/build_database.py` and `scripts/fuel_balance_view.py` of Chapter 7 create, and `data/clean/`, which the scripts of Chapters 5 and 6 write. Chapters 14 and 17 change the database and the folders `data/incoming`, `data/work`, `logs` and `results`; Appendix F explains how to run their solutions on a copy.

## The added files

| File | Built by |
| --- | --- |
| `data/fulmar_fuel_2024.xlsx` | `python tools/make_workbook.py <repo>/data fulmar_fuel_2024.xlsx`, then opened and saved once in a spreadsheet program, so that the workbook stores the results of its formulas |
| `data/shearwater_voyage_log.csv` | `python tools/make_voyage_log.py <repo>/data shearwater_voyage_log.csv` |
| `data/tern_2026_new_template.xlsx` | `python tools/make_new_template.py <repo>/data/fleet/raw/excel/tern_2026.xlsx tern_2026_new_template.xlsx` |
| `data/portal_daily/fleet_2026-04-DD.csv` | `python tools/make_daily_files.py`, run in the project folder after `build_database.py` |
| `reference/reference_curves.csv` | `python tools/make_reference_v1.py`, then `python scripts/new_baseline.py`, in the project folder |
| `reference/regulatory_constants.csv`, `fuel_properties.csv`, `cii_parameters.csv` | typed from the primary texts named in each row's `source` |
| `reference/analyst_notes.csv`, `maintenance_additions.csv` | written by the analyst in Chapters 16 and 17 |
| `data/public/eu_mrv_2025_anon.csv` | `python tools/make_mrv_extract.py <workbook>` from the EMSA THETIS-MRV publication for 2025, as `data/public/SOURCE.md` describes |

Each file built from the repository was rebuilt and found identical: the CSV files byte for byte, the workbooks cell for cell. The MRV extract depends on EMSA's workbook, which is not in the repository.

## Licence

The code is under the repository's `LICENSE` and the synthetic data under `LICENSE-DATA.md`. `data/public/eu_mrv_2025_anon.csv` is not synthetic: it is derived from data published by the European Maritime Safety Agency, and its source and conditions are stated in `data/public/SOURCE.md`.
