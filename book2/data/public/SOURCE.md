# eu_mrv_2025_anon.csv

Source: European Maritime Safety Agency (EMSA), THETIS-MRV, "Publication of information" for the reporting period 2025, version 17 of 22 July 2026, sheet "2025 Full ERs", downloaded from https://mrv.emsa.europa.eu/#public/emission-report.

Changes made: the publication was restricted to three ship types (bulk carrier, container ship, oil tanker); ship names, IMO numbers, companies and verifiers were removed, and each ship is identified instead by an eight-character code derived from its IMO number with an unpublished salt; twelve columns were kept and renamed for the book. Of the publication's two columns of emissions within ports, only the first is kept, so a ship's total can exceed the sum of the four parts in this file. No published value was altered, entries that look wrong included. `tools/make_mrv_extract.py` builds the file from the downloaded workbook.

Conditions: EMSA's notice states that reproduction is authorised provided the source is acknowledged, save where otherwise stated. This file is reproduced on that basis, with the source acknowledged above. The figures are those submitted by companies and their verifiers; EMSA does not modify them, and neither EMSA nor the Commission is responsible for their use here.

Used in: Chapter 15, Section 15.7, and Exercise 15.7 of the book.
