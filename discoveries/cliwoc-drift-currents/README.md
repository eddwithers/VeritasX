# CLIWOC 2.1 — Ocean Drift & The Collapse to Greenwich (`VeritasX`)

**Author:** Edd Withers, with AI research assistance (Hermes/VeritasX orchestration; `openai/gpt-5.4-mini` triage, `google/gemini-helium` analysis & figure QA; see audit section below).  
**Licence:** CC BY 4.0 (code & outputs). Upstream dataset `CLIWOC 2.1` retained by original authors / Historical Climatology mirror.  
**Upstream Data:** `CLIWOC21.ods` (`68,149,913` bytes, SHA-256 `b337420f4bed8fe5ea77bfaca4a70c0ed4c766e8738cf43ac1d19a1c34877a48`; `287,116` mirror rows vs `287,114` codebook prose, `1662–1855`). Coastlines: Natural Earth 110m (Public Domain).

## Summary

Historic ship logbooks in `CLIWOC 2.1` record both dead-reckoned positions (`drLat`, `drLong`) and observed/adjusted positions (`Lat`, `Long`). This package documents three verified findings from that archive without touching the sparse `CurrentDir`/`CurrentSpeed` columns (`6,647` / `4,182` rows):

1. **Cumulative-DR Trap Caught (`H2`):** Raw `obs − dr` is strongly cumulative across consecutive days (`r = +0.9423` NL, `+0.9407` ES, `+0.9426` FR). Plotting raw `obs − dr` produces inflated `~1.4 kt` currents and flips the Gulf Stream backwards (`−18.1 nm/day`). Switching to consecutive-day `Δ(obs − dr)` on matching `(LonInd, LatInd)` with `|Δ| ≤ 60 nm/day` removes cumulative drift and constant meridian offsets.
2. **Two-Way Unbiased Drift Vectors (`N = 15,287` strict consecutive-day steps in `verified_midpoint_results.json`, filtered on `10 ≤ ship_dist ≤ 280 nm/day`; note `unconfounded_results.py` filters on `10 ≤ dist_dr ≤ 280 nm/day`, yielding `15,281` steps — a 6-row boundary difference; `96.5%` NL, `84.7%` post-1820):** Of those `15,287` steps, `13,283` fall inside the `194` well-sampled `5°×5°` grid cells (`N ≥ 20`) tested in the spatial permutation null, and `7,616` fall inside the eight named oceanographic bounding boxes. Within each named box, `n` counts all valid steps entering the box, while `E-bnd` and `W-bnd` sub-counts reflect zonal-heading partitions (`|dr_e| > 20 nm/day`, excluding meridional or near-stationary-longitude days where zonal direction is undefined). Taking the zero-regression midpoint `0.5 × (E-bound + W-bound)` cancels symmetric chip-log speed error and recovers major surface flows across opposite sailing directions:
   - **North Equatorial (Atl, `n = 2,011`):** E-bnd `−4.57` (`570`), W-bnd `−6.28` (`1,080`) → **`−5.42 ± 0.41 nm/day` (`z = −13.4`)**
   - **South Equatorial (Ind, `n = 703`):** E-bnd `−5.91` (`205`), W-bnd `−8.24` (`398`) → **`−7.08 ± 0.66 nm/day` (`z = −10.7`)**
   - **South Equatorial (Atl, `n = 964`):** E-bnd `−1.62` (`45`), W-bnd `−8.83` (`784`) → **`−5.23 ± 1.25 nm/day` (`z = −4.2`)**
   - **Agulhas / Cape (`n = 815`):** E-bnd `−1.16` (`283`), W-bnd `−4.28` (`415`) → **`−2.72 ± 0.82 nm/day` (`z = −3.3`)** *(Port Elizabeth `10°×10°` cell `(-35°, +25°)`: `u = −5.01, v = −2.12 nm/day`)*
   - **North Atlantic Westerlies (`n = 1,535`):** E-bnd `+1.27` (`939`), W-bnd `+1.67` (`405`) → **`+1.47 ± 0.46 nm/day` (`z = +3.2`)**
   - **Null control (`500` spatial permutations, centered, zero regression):** `194` `5°×5°` cells (`N ≥ 20`): observed `4.499 nm/day` vs null `2.668 ± 0.102 nm/day` (max `2.989`), **`z = +18.01σ`, `0/500` exceedances**.
3. **The Collapse to Greenwich (`287,116` rows, `1720–1855`):** `ZeroMeridian == GREENWICH` rises from **`4.9%` pre-1775** to **`78.9%` post-1790**; `LonInd == 2` rises from **`15.6%`** to **`55.8%`** (`0/500` label-shuffle nulls). *(This reflects both navigational adoption of the Nautical Almanac / chronometer and shifts in CLIWOC national archive composition across periods.)*

## Reproducing

Place `CLIWOC21.ods` (SHA-256 verified above) and `ne_110m_land.geojson` in the working folder, then run:

```sh
python3 extract_cliwoc_nav.py
python3 analyze_cliwoc_drift.py
python3 within_cell_unconfounded.py
python3 verify_exact_midpoint.py
python3 render_cliwoc_atlas.py
shasum -a 256 -c SHA256SUMS
```

Dependencies: Python 3.9+, `numpy`, `lxml`, plus headless Chrome only if re-rasterising the SVG to PNG.

## What This Cannot Prove

- Dead-reckoning residuals blend **ocean currents, leeway, compass variation error, wake/chip-log error, and rounding**. They cannot isolate pure Eulerian ocean velocity without independent wind/leeway calibration.
- Paired `obs + dr` rows are **96.5% Dutch (`NL`) and 84.7% post-1820** — not 1750s British logs. Only the Panel B meridian chart covers all major fleets across `1720–1855`.
- The **Roaring Forties** box (`524` eastbound-only rows, `+3.27 nm/day` E) cannot separate chip-log bias from the Antarctic Circumpolar Current inside this dataset.
- The **Gulf Stream** (`+0.43 ± 1.09 nm/day`, `z = +0.4`) is under-sampled by these Dutch routes; the **Canary Current** shows a strong southward drift (`N = −3.11 ± 0.49 nm/day`) but near-zero zonal midpoint (`−0.23 ± 1.44 nm/day`).
- Literature on `CLIWOC` drift and meridian resets already exists; this package contributes a self-verified visual atlas and reproducible cumulative-DR confound check, not a claim of first discovery of ocean currents.
- In strongly trade-wind-asymmetric boxes — most notably **South Equatorial Atlantic** (`45` E-bound vs `784` W-bound steps, `17.4:1` ratio) — step-level standard errors (`±1.25 nm/day`) do not adjust for within-voyage clustering across the small number of eastbound passages, and tack-asymmetric windage/leeway cannot cancel completely.
- Mirror row count (`287,116`) differs by 2 rows from codebook prose (`287,114`).
- Automated checks and AI audits are **not** human peer review.
