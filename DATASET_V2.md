# Version 2: the fleet extension

Version 2 adds nine fictitious ships to the three of version 1. Their files are in `data/fleet/`, and the answer keys are in `truth/fleet/`. Nothing in version 1 has changed: `tests/v1.sha256` lists every version 1 file with its checksum, and `python -m pytest tests` confirms them.

All ships, IMO numbers, voyages, reports, documents and events are invented. The IMO numbers carry invalid check digits.

## Ships

| Ship | Type | dwt | Sister of | Shaft power meter | Raw format | In data from |
| --- | --- | ---: | --- | --- | --- | --- |
| MV Shearwater | Kamsarmax bulk carrier | 81,800 | MV Cormorant | yes | portal CSV | Jan 2023 |
| MV Gannet | Kamsarmax bulk carrier | 81,800 | MV Cormorant | yes | monthly Excel workbooks | Jan 2023 |
| MT Skua | MR product tanker | 49,900 | MT Petrel | no | e-mail (mbox) | Jan 2023 |
| MT Tern | MR product tanker | 49,900 | MT Petrel | no | monthly Excel workbooks | Jan 2023 |
| MV Kittiwake | Container ship, 4,250 TEU | 52,300 | MV Fulmar | yes | agent CSV | Jan 2023 |
| MV Puffin | Supramax bulk carrier | 58,200 | | no | e-mail (mbox) | Jan 2023 |
| MT Albatross | Aframax tanker | 115,400 | | yes | JSON platform export | Jan 2023 |
| MV Guillemot | Feeder container ship, 1,700 TEU | 22,900 | | no | portal CSV | Jan 2023 |
| MV Razorbill | Ultramax bulk carrier | 63,500 | | yes | fixed-width legacy print | 1 Jul 2025 |

Sister ships share hull form, engine and propeller with their version 1 sister, so their reference curves and shop tests are those of the sister. Each ship has its own hull condition, fouling rate, sensor biases and trade. Particulars are in `data/fleet/vessel_particulars_fleet.csv`.

## Reports and time

Ships report as they do at sea:

- **DEPARTURE**, at the commencement of sea passage, when the ship leaves the berth or anchorage. It covers the time in port since the previous report, so its steaming hours are zero.
- **NOON**, at 12:00 ship's time each day at sea, covering the period since the previous report.
- **ARRIVAL**, at the end of sea passage, covering the period since the last noon report.
- **PORT**, at 12:00 ship's time each day in port.

Ships keep zone time: the offset from UTC is the longitude divided by 15, rounded, and the clock is changed by one hour at a time, at night, as the ship crosses zones. A ship steaming east therefore has 23-hour days, and a ship steaming west 25-hour days. In port, ships keep the zone time of the port's longitude. `report_smt` is ship's time and `utc_offset_h` the offset, so that `report_utc = report_smt - utc_offset_h`.

Positions are those of the ship at the report time. Tracks follow great circles between named turning points (Gibraltar, Suez, the Cape of Good Hope and so on), so they keep to the sea.

## Files in `data/fleet/`

| File | Grain | Contents |
| --- | --- | --- |
| `noon_reports_fleet.csv` | one row per report received | The reports of eight ships in one layout (MV Razorbill excepted), with every error, duplicate and first version of a resubmitted report as received |
| `raw/shearwater_vessel_portal.csv`, `raw/guillemot_vessel_portal.csv` | one row per report received | Reporting-portal export: abbreviated headings, coded report type and condition, dates as `02-Jan-2023 12:00`, main engine fuel split into VLSFO and MGO columns |
| `raw/kittiwake_agent_report.csv` | one row per report received | Two lines of text above the headings; units inside the values (`11.72 h`); positions in degrees and minutes; ship's time and zone in one field, `1200 (+3)` |
| `raw/email/skua_YYYY.mbox`, `raw/email/puffin_YYYY.mbox` | one e-mail per report received | Plain-text noon reports in the body; corrected reports marked `(CORRECTED)`; the e-mail's `Date` header is the time of receipt |
| `raw/excel/gannet_YYYY.xlsx`, `raw/excel/tern_YYYY.xlsx` | one sheet per month | Monthly abstract compiled on board: three title rows, merged group headings over two heading rows, ship's time, a TOTAL row of formulas and a signature line below the data |
| `raw/albatross_platform_export.json` | one object per report received | Nested JSON: time, voyage, position, draught, navigation, engine and weather as sub-objects; consumption as a list by consumer |
| `raw/razorbill_legacy_abstract.txt` | one line per report | Fixed-width columns, page headings every 50 lines, latitude and longitude as `DDMM.M` with a hemisphere letter, codes explained in each page heading; where two lines share a time, the second is the corrected report |
| `hindcast/<ship>_hindcast.json` | one record per ship per six hours at sea | Hindcast weather at the ship's position: wind as u and v components in m/s (towards which the air moves), significant wave height, direction from which waves come, peak period, current components in m/s |
| `logger/shearwater_logger_5min.parquet` | one row per five minutes | MV Shearwater, 1 July 2025 to 30 June 2026: position, heading, log and GPS speed, shaft speed and power, main engine fuel flow, rudder angle. The timestamp is the logger's own clock |
| `documents/INSP-*.txt` | one file per inspection | Underwater inspection and dry-dock survey reports in free text, rating each hull area on the 0 to 4 scale of resolution MEPC.378(80) |
| `bunker_log_fleet.csv` | one row per delivery | Bunker delivery note quantities, density, LCV and sulphur |
| `maintenance_log_fleet.csv` | one row per event | Disclosed maintenance: cleanings, polishing, inspections, dry dockings, sensor repairs |
| `vessel_particulars_fleet.csv`, `hydrostatics_fleet.csv`, `reference_curves_fleet.csv`, `engine_shop_test_fleet.csv` | as in version 1 | Ship data for the nine ships |
| `ports.csv` | one row per port | Position, EU or EEA membership and emission control area of each port used |

### Columns of `noon_reports_fleet.csv`

The columns of version 1's `noon_reports.csv`, with the hindcast columns removed (the hindcast is a separate feed), and these added: `report_id`, `revision` (1 for a report as first sent, 2 for a corrected version), `received_utc` (empty for the Excel ships, whose abstracts record no receipt times), `report_smt`, `utc_offset_h`, `lat`, `lon` and `course_deg`.

Units are those of version 1: nautical miles, knots, metres, kilowatts, tonnes and MJ/kg. Report IDs of the Excel ships, whose source has none, are the ship's three-letter code and a number in time order.

## Faults

The reports contain the faults a quality layer must find, listed in `truth/fleet/injected_errors.csv`: decimal slips in distance and fuel, speed over ground and through water exchanged, loading condition mistagged, transposed digits in a draught, missing values, zero shaft power, a ROB mistyped by 100 tonnes, and duplicated reports.

About 1.5 per cent of reports of the ships with e-mail, portal, agent, JSON and legacy formats were resubmitted: a first version with a mistake, and a corrected version received between 6 and 72 hours later. Both versions are kept in the raw files and in the harmonised file. `truth/fleet/resubmissions.csv` lists them.

Undisclosed events (`truth/fleet/hidden_events.csv`):

| Ship | Event | Period |
| --- | --- | --- |
| MV Gannet | Torque meter zero shift, reading 3 per cent high | until recalibration on 20 January 2025 |
| MT Skua | Idle at a warm anchorage, reported only as port days | 13 days in May and June 2024 |
| MV Kittiwake | Speed log fault, reading about 0.6 knots low, sometimes blank | until repair on 18 April 2025 |
| MT Albatross | Propeller damage, 4 per cent more power for the same speed | until the dry docking of April 2025 |
| MV Puffin | Fuel valve fault, SFOC rising from 1.5 to 7 per cent above normal | until overhaul on 25 September 2024 |
| MV Razorbill | Hull cleaning arranged by charterers and not logged | November 2025 |

MV Razorbill's speed log also reads about a quarter of a knot high; `truth/fleet/truth_reports.csv` gives the bias for every report.

The logger record has gaps, a frozen speed log, torque-meter dropouts and a clock that gains 1.8 seconds a day, is reset to GPS time on the first of each month, and misses two resets (`truth/fleet/logger_faults.csv`).

## Files in `truth/fleet/`

| File | Contents |
| --- | --- |
| `noon_reports_fleet_clean.csv` | Every report of all nine ships, MV Razorbill included, without errors, duplicates or first versions |
| `truth_reports.csv` | For each report: true hull resistance factor `F`, propeller factor, true speed loss, true speed through water and power, displacement, true SFOC, speed log bias, true significant wave height and true main engine fuel |
| `truth_daily.csv` | True hull resistance factor and propeller factor for each ship and UTC day |
| `injected_errors.csv`, `resubmissions.csv`, `hidden_events.csv`, `logger_faults.csv` | As described above |
| `events.csv` | Every maintenance event, disclosed or not, with the hull factor before and after |
| `inspection_ratings.csv` | The fouling rating and coverage stated for each area in each inspection document |
| `bunker_log_truth.csv` | Bunker deliveries with the quantity actually received |

The hull resistance factor `F` is the ratio of the power the hull needed to the power the same hull would have needed when clean, at the same speed, displacement and weather, as in version 1.

## Rebuilding

```
python tools/generate_fleet.py --out ../rebuild
```

writes `data/fleet/` and `truth/fleet/` from the fixed seed 20260. CSV, JSON, text and mbox files rebuild byte for byte on Python 3.10 to 3.14 with pandas 2.3 or 3.1; the Parquet file and the Excel workbooks rebuild with identical content (the Parquet metadata records the versions of pandas and pyarrow that wrote it, and the workbooks carry internal timestamps). `tools/parse_raw.py` holds reference readers for the raw formats, and the tests check that they reproduce `noon_reports_fleet.csv` exactly.
