# CLIWOC 2.1 — Ocean Currents & The Collapse to Greenwich (`Target #34`)

**Status:** Release v1.0.0 — Reproducible open-data audit package archived for public verification (automated integrity checks passed; not human peer-reviewed).

---

## Plain-English Summary
Sailing ships from 1662–1855 tracked two positions in their logbooks: where their compass and speed-log *thought* they were (dead reckoning), and where the sun, stars, or coastlines *actually* put them. By taking the day-to-day gap between those two numbers across **15,287 consecutive ship-days** (`15,281` under the `dist_dr` filter in `within_cell_unconfounded.py`) — without ever touching the sparse `CurrentSpeed` column — **four major ocean currents and the North Atlantic drift emerge unmistakably**, even when comparing ships sailing in *opposite* directions through the exact same water. On the full **287,116-row** archive (`1720–1855`), the same logbooks watch the world's chaotic patchwork of national prime meridians (Tenerife, Cadiz, Paris, London, Lizard) collapse onto **Greenwich** (`4.9%` pre-1775 → `78.9%` post-1790).

## Key Verified Numbers
- **Source:** `CLIWOC21.ods` (`68,149,913` bytes, SHA-256 `b337420f4bed8fe5ea77bfaca4a70c0ed4c766e8738cf43ac1d19a1c34877a48`; `287,116` mirror rows vs `287,114` codebook prose).
- **Critical bug caught before mapping (`H2`):** Raw `obs − dr` is **cumulative**, not daily-reset (lag-1 autocorrelation `r = +0.9423` NL, `+0.9407` ES, `+0.9426` FR). Anyone plotting raw `obs − dr` gets inflated `1.4 kt` errors and flips the Gulf Stream backwards (`−18.1 nm/day`). Switching to consecutive-day `Δ(obs − dr)` on identical `(LonInd, LatInd)` with `|Δ| ≤ 60 nm/day` cancels both cumulative drift and constant meridian offsets.
- **Unbiased Two-Way Midpoint `0.5 × (E-bound + W-bound)` — Zero Regression (`N = 15,287` daily steps; `96.5%` NL, `84.7%` post-1820):**
  - **North Equatorial (Atl, `n = 2,011`):** E-bnd `−4.57` (`570`), W-bnd `−6.28` (`1,080`) → **`−5.42 ± 0.41 nm/day` (`z = −13.4`)** [PASS]
  - **South Equatorial (Ind, `n = 703`):** E-bnd `−5.91` (`205`), W-bnd `−8.24` (`398`) → **`−7.08 ± 0.66 nm/day` (`z = −10.7`)** [PASS]
  - **South Equatorial (Atl, `n = 964`):** E-bnd `−1.62` (`45`), W-bnd `−8.83` (`784`) → **`−5.23 ± 1.25 nm/day` (`z = −4.2`)** [PASS]
  - **Agulhas / Cape (`n = 815`):** E-bnd `−1.16` (`283`), W-bnd `−4.28` (`415`) → **`−2.72 ± 0.82 nm/day` (`z = −3.3`)** [PASS] *(off Port Elizabeth `(-35°, +25°)`: `u = −5.01, v = −2.12 nm/day`)*
  - **North Atlantic Westerlies (`n = 1,535`):** E-bnd `+1.27` (`939`), W-bnd `+1.67` (`405`) → **`+1.47 ± 0.46 nm/day` (`z = +3.2`)** [PASS]
  - **Gulf Stream / N Atl (`n = 468`):** E-bnd `+0.49` (`352`), W-bnd `+0.36` (`66`) → `+0.43 ± 1.09 nm/day` (`z = +0.4`) [under-sampled / weak]
  - **Canary Current (`n = 582`):** E-W midpoint `−0.23 ± 1.44` (`z = −0.2`); N-S drift **`−3.11 ± 0.49 nm/day` (`z = −6.3`)** south!
  - **Roaring Forties (`n = 538`):** **ONE-WAY ONLY** (`524` E-bound, `+3.27 nm/day` E) — log-line speed bias unseparated!
- **Spatial Null Control (`500` permutations, zero regression, centered):**
  - Observed `194` `5°×5°` cells (`N ≥ 20`): **`4.499 nm/day`** vs Null `500`: **`2.668 ± 0.102 nm/day`** (max `2.989`) → **`z = +18.01σ`, `0 / 500` exceedances.**
- **Artifacts:**
  - `PREREG.md`
  - `cliwoc_nav.tsv.gz` (`9.72 MB`)
  - `drift_analysis.json`, `unconfounded_results.json`, `verified_midpoint_results.json`, `atlas_data.json`
  - `cliwoc_ghost_currents_atlas.svg` & `cliwoc_ghost_currents_atlas.png` (`2400×1680 px` at 1.5× scale)

## What This Cannot Prove
- Dead-reckoning residuals blend **ocean currents + leeway + compass variation error + wake/log-line error + rounding**.
- Paired `obs + dr` rows are **96.5% Dutch (`NL`) and 84.7% post-1820** — not 1750s British logs. (Only Panel B spans all four major fleets across `1720–1855`.)
- `Roaring Forties` (`524` E-bound only) cannot separate chip-log bias from the Antarctic Circumpolar Current inside CLIWOC alone.
- `Gulf Stream` is weakly sampled by these Dutch routes.
- Prior-art literature on CLIWOC drift and meridian conventions already exists; this work contributes a clean, self-verified, reproducible visual atlas and explicit endogeneity/cumulative-DR methodological warning.
- Automated checks are never human peer review.
