# Changes

## 2.0.0 (December 2026)

### Added

- **Fleet extension.** Nine more ships in `data/fleet/` with their answer key in `truth/fleet/`, January 2023 to June 2026: noon reports in seven source formats (three CSV layouts, e-mail, Excel, JSON and fixed-width text), a JSON hindcast feed, a second high-frequency logger record, inspection reports, and bunker and maintenance records. `DATASET_V2.md` describes the files and the planted faults.
- `tools/generate_fleet.py`, `tools/fleet_design.py` and `tools/fleetsim.py`, which rebuild the fleet extension from a fixed seed, and `tools/parse_raw.py`, the reference readers for the raw formats.
- `tests/`: checks that the data files of version 1 are unchanged and that the raw and harmonised fleet files agree. The continuous-integration workflow now runs them and rebuilds the fleet extension.
- `book2/`: the code, tests, reference files, added data and exercise solutions of the second book, *Vessel Performance Data Methods*. See `book2/README.md`.
- `paper/`: a short paper describing the dataset.

### Corrected (first book, Chapter 8)

These corrections change three figures and five values in `numbers.json`. No data file of version 1 has changed.

- **Carbon factor of VLSFO.** VLSFO is now counted in the heavy fuel oil class (3.114 t CO₂ per tonne), as a residual grade (RME to RMK) under the 2022 EEDI calculation guidelines, MEPC.364(79). Version 1 used the light fuel oil factor, 3.151.
- **Annual totals.** The CII, ETS and FuelEU calculations now use the new function `vpa_helpers.totals_noon`, which removes only duplicates, corrects decimal slips and estimates a missing main-engine figure on a day at sea. Version 1 used `clean_noon`, which drops every report that fails any quality rule and so understated annual fuel and distance by 2 to 9 per cent.
- **FuelEU limits.** The limits are calculated exactly as 91.16 × (1 − reduction), for example 89.3368 for 2025 to 2029, instead of being rounded to two decimals.
- Regenerated: `figs/f6_4_speed.png`, `figs/f8_1_cii.png`, `figs/f8_3_three_ships.png`. Changed values: `c6_speed`, `c8_cii`, `c8_cii_proj`, `c8_cii_cut_2030`, `c8_three`. `worked_examples.py` checks the revised values of Chapter 8 (83 checks).

### Other

- `.gitattributes` keeps text and binary files of the fleet extension byte-identical across platforms.
- `requirements.txt` records the versions tested for the fleet extension: Python 3.10 with pandas 2.3, and 3.11 and 3.14 with pandas 3.1.

## 1.0.2

Reproduces identically on pandas 3 and on every platform.

## 1.0.1

Zenodo metadata added.

## 1.0.0

First release.
