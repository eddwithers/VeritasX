# PREREG.md — [Short Investigation Title]

- **Frozen:** YYYY-MM-DD (before measuring the target slice)
- **Investigator:** [Name / handle] (disclose any AI assistance used)
- **Domain:** [Astronomy / Art Provenance / Historical Records / Stylometry / Earth & Ecology / Geospatial / Mathematics]
- **Target licence & ethics check:** [Open licence confirmed; `robots.txt` respected; zero living-person harm]

## 1. Research Question & Falsifiable Hypothesis
State the single concrete question this run answers and what numerical result would confirm vs refute it.

## 2. Primary Data Source(s)
- Name, version/release date, URL/DOI, licence, slice size, and SHA-256 of frozen local inputs.
- Raw primary artefact inspected directly (FITS cutout, IIIF scan, TEI-XML, original spreadsheet, or formal proof certificate).

## 3. Known-Positive Control (Must Pass First)
Name one established ground-truth case the pipeline must recover before trusting any novel output.

## 4. Null / Randomized / Open-Set Negative Controls
Specify at least 400 shuffled, shifted, or randomized controls — plus out-of-set decoys if running any matcher or classifier — and the exact pass threshold (`0/400` or calibrated `p_emp`).

## 5. Independent Verification & Reproducibility
- Standalone offline checker command (`python3 verify.py` or `bash run_checks.sh`).
- Deterministic seed policy and checksum manifest (`SHA256SUMS`).

## 6. What This Cannot Prove
List explicitly what a positive result will *not* establish (confounders, print-shop/OCR/sensor bias, dating limits, closed-set assumptions, and `AI audit != human peer review`).

## 7. Deviations Log (Fill Only If Calibration Forces a Change)
Do not edit sections 1–6 silently after seeing target results. Log every justified methodological change and its reason here.
