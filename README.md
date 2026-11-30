# Vessel and Fleet Performance: Companion Dataset and Code

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24667107.svg)](https://doi.org/10.5281/zenodo.24667107)

A synthetic three-ship fleet with known ground truth, and Python scripts for learning and testing vessel performance analysis: speed-power modelling, environmental correction, speed-log bias, noon-report data quality, ISO 19030 indicators, statistical models, hull-cleaning decisions, time-charter performance claims and carbon-regulation calculations.

Because the data are synthetic, the true hull condition, sensor biases and planted reporting errors are published in `truth/`. You can check any method against the right answer, which real operational data never allow.

This is the companion material to *Vessel and Fleet Performance Analytics and Management: Hull and Propeller Monitoring, Performance Claims and Carbon Compliance in Practice* by Rizwan Ali Mondal (forthcoming). It can also be used on its own for teaching and self-study.

## The fleet

All ships, voyages and reports are fictitious. Nothing here describes a real ship or company. The IMO numbers are deliberately given invalid check digits so they cannot match a real vessel.

| Ship | Type | Size | Data |
| --- | --- | --- | --- |
| MV Cormorant | Kamsarmax bulk carrier | 81,800 dwt | Noon reports, plus a 15-minute logger record |
| MT Petrel | MR product tanker | 49,900 dwt | Noon reports (no shaft power meter) |
| MV Fulmar | Container ship | 4,250 TEU | Noon reports |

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

**About `truth/`:** do your own analysis first, then open it. Because the answers are public, instructors setting assessed work should generate a private fleet with their own seed, for example `python tools/generate_dataset.py --seed 4711 --out ../assessment_fleet`, and keep that seed and its `truth/` folder to themselves.

## Planted faults

The noon reports contain the kinds of error found in real fleets, including missing values, duplicated reports, decimal slips in distance, fuel and wave height, wind reported in m/s instead of knots, swapped speed over ground and speed through water, stuck sensors, mistagged loading condition, mismatched steaming hours and zero power readings. There are also unrecorded events, such as an idle period that fouls a hull. `truth/injected_errors.csv` and `truth/hidden_events.csv` list them all.

## Citation

If you use this material, please cite it. GitHub's "Cite this repository" button gives the reference in APA and BibTeX formats, taken from `CITATION.cff`.

> Mondal, R. A. (2026). *Vessel and Fleet Performance: Companion Dataset and Code* [Data set and software]. Zenodo. https://doi.org/10.5281/zenodo.24667107

This DOI always points to the latest version. To cite a specific version, use the version DOI shown on the Zenodo page (v1.0.1 is https://doi.org/10.5281/zenodo.24667108).

## Licences

- Code (`*.py`): MIT licence, see `LICENSE`.
- Data, figures and `numbers.json`: Creative Commons Attribution 4.0 (CC BY 4.0), see `LICENSE-DATA.md`.

Figure `figs/f1_2_schultz.png` plots values published by Schultz (2007), *Biofouling* 23(5), 331-341. Please cite that paper when you use the figure.

## Disclaimer

This material is for education. It is not a performance-monitoring product, and the regulatory and contractual calculations are illustrations, not legal or compliance advice. Regulatory parameters change; check them against the current texts before relying on them.
