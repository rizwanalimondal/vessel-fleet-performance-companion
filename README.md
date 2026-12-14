# Vessel and Fleet Performance: Companion Dataset and Code

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24667107.svg)](https://doi.org/10.5281/zenodo.24667107)

A synthetic fleet with known ground truth, and Python scripts for learning and testing vessel performance analysis: speed-power modelling, environmental correction, speed-log bias, noon-report data quality, ISO 19030 indicators, statistical models, hull-cleaning decisions, time-charter performance claims and carbon-regulation calculations.

Because the data are synthetic, the true hull condition, sensor biases and planted reporting errors are published in `truth/`. You can check any method against the right answer, which real operational data never allow.

This is the companion material to *Vessel and Fleet Performance Analytics and Management: Hull and Propeller Monitoring, Performance Claims and Carbon Compliance in Practice* by Rizwan Ali Mondal (forthcoming), and, from version 2, to its companion volume on Python, SQL and statistics for fleet performance analysis. It can also be used on its own for teaching and self-study.

## The fleet

All ships, voyages and reports are fictitious. Nothing here describes a real ship or company. The IMO numbers are deliberately given invalid check digits so they cannot match a real vessel.

| Ship | Type | Size | Data |
| --- | --- | --- | --- |
| MV Cormorant | Kamsarmax bulk carrier | 81,800 dwt | Noon reports, plus a 15-minute logger record |
| MT Petrel | MR product tanker | 49,900 dwt | Noon reports (no shaft power meter) |
| MV Fulmar | Container ship | 4,250 TEU | Noon reports |

Version 2 adds nine ships in `data/fleet/` (see [Version 2: the fleet extension](#version-2-the-fleet-extension)). The three ships above and every data file of version 1 are unchanged; version 2 also corrects three calculations of the first book, Chapter 8 (see `CHANGELOG.md`).

The period runs from January 2023 to June 2026: noon reports in three source formats, hindcast weather and current, bunker deliveries, maintenance and dry-docking records, hydrostatics, engine shop test data and reference speed-power curves.

## Quick start

Requires Python 3.10 or later; a current release (3.12 or later) is recommended, since 3.10 reached end of life in October 2026. Tested with pandas 2.3 and pandas 3.1.

```
pip install -r requirements.txt
python worked_examples.py      # 83 checks of the hand-worked examples in the book
python fig_ch1_2.py            # regenerates the Chapter 1-2 figures and quoted values
```

## Contents

| Path | What it holds |
| --- | --- |
| `data/` | The public dataset: noon reports, logger data, bunkers, maintenance, particulars, hydrostatics, shop test, reference curves |
| `data/raw_exports/` | The same noon reports as exported by three different reporting systems, for practice in harmonising formats |
| `truth/` | Answer key: true daily hull and engine state, hidden events, every injected error, clean noon reports, exercise answers |
| `harmonise.py` | Parses the raw exports and checks the result against `data/noon_reports.csv` |
| `common.py`, `vpa_helpers.py` | Shared loading and analysis functions |
| `fig_ch1_2.py` to `fig_ch10.py` | Regenerate every figure in `figs/` and every value in `numbers.json` |
| `worked_examples.py` | Recomputes the book's hand-worked examples and compares them with the printed values |
| `tools/generate_dataset.py` | Rebuilds `data/` and `truth/` from a fixed seed (19030), byte for byte on any platform. `--seed` and `--out` produce a different fleet for assessed work |
| `data/fleet/`, `truth/fleet/` | Version 2: nine more ships, their raw files in six formats, hindcast feed, logger record, inspection reports and answer keys |
| `tools/generate_fleet.py`, `tools/parse_raw.py` | Rebuild the fleet extension; reference readers for its raw formats |
| `book2/` | The code, tests, reference files, added data and exercise solutions of the second book, *Vessel Performance Data Methods*; see `book2/README.md` |
| `tests/` | Checks that version 1 is unchanged and that the raw and harmonised files agree |

**About `truth/`:** do your own analysis first, then open it. Because the answers are public, instructors setting assessed work should generate a private fleet with their own seed, for example `python tools/generate_dataset.py --seed 4711 --out ../assessment_fleet`, and keep that seed and its `truth/` folder to themselves.

## Version 2: the fleet extension

Version 2 adds nine fictitious ships, so that fleet-level work (SQL, sister-ship comparison, benchmarking, regulatory pooling) has enough ships, and so that the raw data are as varied as the files a performance office actually receives. `DATASET_V2.md` describes every file.

| Ship | Type | Sister of | Raw format |
| --- | --- | --- | --- |
| MV Shearwater | Kamsarmax bulk carrier | MV Cormorant | Reporting-portal CSV, plus a five-minute logger record (Parquet) |
| MV Gannet | Kamsarmax bulk carrier | MV Cormorant | Monthly Excel workbooks with merged header cells |
| MT Skua | MR product tanker | MT Petrel | Noon reports as e-mails (mbox) |
| MT Tern | MR product tanker | MT Petrel | Monthly Excel workbooks |
| MV Kittiwake | Container ship, 4,250 TEU | MV Fulmar | Agent's CSV with units inside the values |
| MV Puffin | Supramax bulk carrier | | E-mails (mbox) |
| MT Albatross | Aframax tanker | | Nested JSON export from a reporting platform |
| MV Guillemot | Feeder container ship, 1,700 TEU | | Reporting-portal CSV |
| MV Razorbill | Ultramax bulk carrier | | Fixed-width print file from a legacy system; taken into management on 1 July 2025 |

What is new in the data:

- Positions, courses and ship's time. Every report gives latitude and longitude, and ships keep zone time, so that reporting days of 23 and 25 hours occur as clocks are advanced or retarded.
- Realistic report types: departure and arrival reports at the end and start of sea passage, separate from the daily noon reports.
- Resubmitted reports: a first version with a mistake and a corrected version received later, both kept (`truth/fleet/resubmissions.csv`).
- A hindcast feed in JSON, six-hourly along each ship's track, with wind and current as vector components in m/s.
- A year of five-minute logger data for MV Shearwater with gaps, a frozen speed log, torque-meter dropouts and a drifting logger clock (`truth/fleet/logger_faults.csv`).
- Eighteen underwater-inspection and dry-dock survey reports in free text, with the fouling ratings they contain in `truth/fleet/inspection_ratings.csv`.
- Disclosed maintenance, and undisclosed events (a torque-meter zero shift, an idle period, a speed-log fault, propeller damage, a fuel-valve fault and an unrecorded hull cleaning) in `truth/fleet/hidden_events.csv`.

`data/fleet/noon_reports_fleet.csv` holds the reports of eight ships in one layout, exactly as the reference readers in `tools/parse_raw.py` produce them from the raw files. MV Razorbill is left out on purpose: bringing a new ship into the pipeline is the capstone exercise of the companion volume.

`tools/generate_fleet.py` rebuilds `data/fleet/` and `truth/fleet/` from a fixed seed (20260). The CSV, JSON, text and mbox files rebuild byte for byte; the Parquet file and the Excel workbooks rebuild with identical content. `python -m pytest tests` confirms that the version 1 files are unchanged and that the raw files and the harmonised file agree.

## Planted faults

The noon reports contain the kinds of error found in real fleets, including missing values, duplicated reports, decimal slips in distance, fuel and wave height, wind reported in m/s instead of knots, swapped speed over ground and speed through water, stuck sensors, mistagged loading condition, mismatched steaming hours and zero power readings. There are also unrecorded events, such as an idle period that fouls a hull. `truth/injected_errors.csv` and `truth/hidden_events.csv` list them all.

## Citation

If you use this material, please cite it. GitHub's "Cite this repository" button gives the reference in APA and BibTeX formats, taken from `CITATION.cff`.

> Mondal, R. A. (2026). *Vessel and Fleet Performance: Companion Dataset and Code* [Data set and software]. Zenodo. https://doi.org/10.5281/zenodo.24667107

This DOI always points to the latest version. To cite a specific version, use the version DOI shown on the Zenodo page (v1.0.1 is https://doi.org/10.5281/zenodo.24667108; v1.0.2 is https://doi.org/10.5281/zenodo.24697158).

## Licences

- Code (`*.py`): MIT licence, see `LICENSE`.
- Data, figures and `numbers.json`: Creative Commons Attribution 4.0 (CC BY 4.0), see `LICENSE-DATA.md`.

Figure `figs/f1_2_schultz.png` plots values published by Schultz (2007), *Biofouling* 23(5), 331-341. Please cite that paper when you use the figure.

## Disclaimer

This material is for education. It is not a performance-monitoring product, and the regulatory and contractual calculations are illustrations, not legal or compliance advice. Regulatory parameters change; check them against the current texts before relying on them.
