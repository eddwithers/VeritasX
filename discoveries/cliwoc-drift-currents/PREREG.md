# PREREG — CLIWOC 2.1 Dead-Reckoning Drift & Meridian-Reset Atlas (Target #34)

Frozen before computing any `(Long - drLong, Lat - drLat)` residuals.
Source (read-only): `./CLIWOC21.ods`
- Size: `68,149,913` bytes
- SHA-256: `b337420f4bed8fe5ea77bfaca4a70c0ed4c766e8738cf43ac1d19a1c34877a48`
- Rows (mirror): `287,116` (`1662–1855`; note CLIWOC codebook prose states `287,114`).

## Primary Questions
- **H1 (Single-day drift → ocean currents):** For non-anchored open-ocean logbook rows containing both a dead-reckoned position (`drLat`, `drLong`) and a separate observed/adjusted position (`Lat`, `Long`) referenced to the same `ZeroMeridian`, does the residual vector `Δlon·cos(φ) = (Long - drLong)·cos(φ)`, `Δlat = (Lat - drLat)` recover the direction and relative strength of major global surface ocean currents **without** using the sparse `CurrentDir`/`CurrentSpeed` columns?
- **H2 (Wait — check sign & step convention first!):** Before interpreting `Long - drLong` as a *daily* current vector, test on consecutive rows of the same `(ShipName, VoyageIni, C1)` whether `(drLat, drLong)` resets from the previous day's `(Lat, Long)` (single-day drift) OR accumulates cumulatively over days (requiring `δ(Long - drLong)/dt` between consecutive days, AND zero meridian switches between days).
- **H3 (Meridian-reset & longitude-era shift):** Map `ZeroMeridian` conventions, `LonInd` provenance flags, and pre- vs post-chronometer longitude residuals across `NL`, `UK`, `ES`, and `FR` fleets from `1662–1855`.

## Inclusion / Exclusion Rules (Frozen)
1. Exclude `Anchored != '0'` (anchored / harbour entries).
2. Exclude missing `LatDeg`, `LongDeg`, `drLatDeg`, `drLongDeg`, or ambiguous hemisphere flags outside `{'N','S'}` / `{'E','W'}`.
3. Wrap longitude differences cleanly to `(-180, +180]`.
4. **Unit/typo guard:** Flag and exclude single-day jumps with `|Δlat| > 2.5°` or `|Δlon·cos(φ)| > 2.5°` (meridian switches, typos, multi-day cumulative gaps); separately inspect the rejected distribution so we do not hide real multi-day drift!
5. **Crucial confound test:** Test `LonInd` stratification separately (e.g. `LonInd = 2` chronometer/astronomical fix vs `LonInd = 1` DR/other, `LonInd = 6` coastal landmark), AND check correlation against `Decl` (magnetic declination), `PosCoastal`, and ship direction `CMG` (leeway bias check!).

## Known Positive Controls (Frozen Regions — Expected Sign of `obs - dr`)
1. **Agulhas Current** (`28°S–39°S, 16°E–36°E`): expect strong **west-southwest** drift (`Δlon < 0`, `Δlat < 0`, `p < 1e-4`).
2. **North Equatorial / Trade-Wind Drift (Atlantic)** (`6°N–20°N, 65°W–20°W`): expect **westward** drift (`Δlon < 0`, `p < 1e-4`).
3. **South Equatorial Current (Atlantic / Indian)** (`2°N–18°S, 40°W–10°E` & `8°S–20°S, 50°E–105°E`): expect **westward** drift (`Δlon < 0`, `p < 1e-4`).
4. **Gulf Stream / North Atlantic Drift** (`32°N–44°N, 76°W–40°W`): expect **east-northeast** drift (`Δlon > 0`, `Δlat > 0`, `p < 1e-4`).
5. **Antarctic Circumpolar / Roaring Forties** (`38°S–52°S, 20°E–120°E`): expect **eastward** drift (`Δlon > 0`, `p < 1e-4`).

## Null Control (Frozen)
- `500` spatial permutations shuffling `(u, v)` residual vectors randomly across occupied `4°×4°` grid cells (minimum `N >= 25` observations per cell). Compare observed regional mean vector magnitude and directional alignment score against the null distribution.

## Epistemic Boundary (Declared Upfront)
- Historical dead-reckoning residuals blend **ocean currents + leeway + compass variation error + log-line speed error + human rounding**. They cannot isolate pure Eulerian ocean velocity to modern satellite-altimetry precision without validating against wind/leeway and `Decl`.
- Any unverified `CLIWOC` mirror row vs codebook discrepancy (`287,116` vs `287,114`) is reported verbatim.
- Automated checks and AI audits are never human peer review.
