---
title: 'A synthetic fleet with known ground truth for teaching vessel performance analysis'
tags:
  - Python
  - maritime engineering
  - ship performance monitoring
  - hull fouling
  - noon reports
  - synthetic data
  - data quality
authors:
  - name: Rizwan Ali Mondal
    orcid: 0009-0007-1510-8267
    affiliation: 1
affiliations:
  - name: Navallogic Solutions, Pune, India
    index: 1
date: 30 November 2026
bibliography: paper.bib
---

# Summary

Ships lose efficiency in service as the hull and propeller foul and the engine wears. Shipowners, managers and charterers estimate that loss from operational data, mostly daily "noon reports" sent by the crew, and the estimate now drives hull-cleaning decisions, contractual speed and consumption claims, and the carbon-intensity ratings and emissions costs that ships face under current regulation. The estimate is hard to get right. Noon reports are daily averages typed by hand, speed logs drift, weather and current must be removed, and the methods in common use are rarely checked against a known answer, because in real operations the true hull condition is never known.

This learning module supplies a known answer. It is a synthetic fleet of three fictitious ships (a Kamsarmax bulk carrier, an MR product tanker and a 4,250 TEU container ship) followed from January 2023 to June 2026, with noon reports merged with hindcast weather and current, the same reports as exported by three different reporting systems, a 15-minute logger record for one ship, bunker deliveries, maintenance and docking records, hydrostatics, engine shop test data and reference speed-power curves. The generator records the ground truth alongside the data: the daily hull and engine condition, the speed-log bias, every unrecorded event, and every planted reporting error. Python scripts reproduce each figure and quoted value of a companion textbook [@mondal_book], and 83 automated checks recompute its worked examples. Version 2 adds nine ships whose reports arrive in seven source formats, for a second volume on data methods. The material is archived at @mondal_dataset.

# Statement of need

Vessel performance analysis is taught, where it is taught at all, from two kinds of example. Textbook examples with invented round numbers show the calculation but none of the difficulty, and real fleet data, where it can be shared at all, cannot show whether an analysis reached the right answer. Learners therefore meet the field's characteristic errors for the first time in practice: unfiltered weather, uncorrected speed-log bias, decimal slips and unit errors in noon reports, regression dilution, and confidence intervals too narrow for autocorrelated data. ISO 19030 [@iso19030] specifies one measurement method but most ships cannot meet its data requirements, and published research datasets of in-service ship performance are scarce and seldom carry ground truth.

The module fills this gap for students of marine engineering, naval architecture and maritime business, and for analysts new to performance work. Because the truth is published, a learner can test any method, from a simple filter to a machine-learning model, and see how far its estimate is from the true value and why. Instructors can set open-ended projects and mark them against a known result. The data can be used without the book, and every file is released under open licences (CC BY 4.0 for data, MIT for code).

# Learning objectives

After working through the module, a learner should be able to:

1. Harmonise noon reports from heterogeneous sources and verify the result against a reference file.
2. Detect and correct common reporting errors, and measure how many a set of quality rules finds.
3. Fit and validate speed-power reference curves and apply wind, wave, draught and current corrections.
4. Estimate speed-log bias from current hindcasts.
5. Estimate hull and propeller performance trends, and the effect of cleaning or docking events, with honest uncertainty.
6. Monitor engine specific fuel oil consumption and design alarms that balance detection delay against false alarms.
7. Quantify a time-charter speed and consumption claim, and the carbon-intensity and emissions-cost consequences of a performance loss.

# Content

The repository holds the public dataset (`data/`), the answer key (`truth/`), shared helper functions, one script per group of book chapters, the worked-example checks, a parser for the three raw export formats, and the generator that rebuilds every file from a fixed seed. Planted faults include missing values, duplicated reports, decimal slips in distance, fuel and wave height, wind reported in the wrong unit, swapped speed over ground and through water, stuck sensors, mistagged loading condition and zero power readings, and unrecorded events such as an idle period in warm water that fouls a hull. Hindcast fields are modelled on the ERA5 reanalysis [@hersbach2020], and the fouling penalties follow published roughness and fouling results [@schultz2007; @townsin2003]. The scripts use NumPy [@harris2020], pandas [@mckinney2010], statsmodels [@seabold2010], SciPy, scikit-learn and Matplotlib, and run in a few minutes on a laptop. A continuous-integration check reruns the worked examples and the parser on every change.

# Instructional design

The module follows a problem-first sequence. Each topic starts from an operational question, such as whether a disputed speed shortfall is real or whether a hull should be cleaned, and the learner answers it from the data before opening the answer key. The answer key is kept in a separate folder so that instructors can withhold it until work is submitted. Exercises range from single calculations to five open-ended projects, including a fleet data-quality report, a hull analysis of a ship the book does not analyse, and a cleaning policy for the fleet. Because the data are synthetic, the projects have known answers without being trivial: a good submission states its analytical choices and shows their effect on the result.

# Experience of use

**[Fill in before submission. JOSE expects a description of real use in teaching or learning. State honestly how the material has been used so far: for example, how many students, colleagues or interview candidates worked through which exercises, what they found difficult, and what you changed as a result. If it has not yet been used, run a short pilot first.]**

# Story of the project

The author spent five years at sea as a marine engineer on tankers, producing the noon reports that performance analysis depends on, and five years ashore in fleet data management, condition monitoring and vessel performance analysis. The same mistakes recurred in shore offices, and new analysts had no safe material on which to learn to avoid them. The dataset began as the teaching material for a textbook on vessel and fleet performance [@mondal_book] and grew into a self-contained module when it became clear that the data, with their ground truth, were useful on their own.

# AI usage disclosure

**[Fill in. State which AI tools, if any, were used in writing the code, generating the data, preparing the documentation or drafting this paper, and how their output was checked.]**

# Acknowledgements

**[Fill in, or delete if none.]**

# References
