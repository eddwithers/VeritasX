# CLAIM — Getty Knoedler Stock Books (1848–1971) × NGA & Met Provenance Linkages

- **Status:** `VERIFIED PRIMARY-SOURCE PROVENANCE BRIDGE (n=1) + UNLINKED GETTY OPEN-DATA CROSSWALK (n=39)`
- **Author:** Edd Withers (`ORCID: 0009-0003-1069-2928`, with AI research assistance acknowledged)
- **Zero wrongdoing / zero bilocation claimed:** This release reports strictly verified archival metadata linkages and one missing museum provenance step (`NGA 1963.1.1`); zero cases of wartime wrongdoing or physical bilocation are claimed.

## Summary of Verified Evidence (`verify_knoedler_bridges.py`)

| Category | Count | Key Verification |
|---|---|---|
| Missing NGA provenance bridge (`NGA 1963.1.1` Legros) | `1` | Original 3,000 px Getty IIIF scan (`FL4156595.jpg`, Stock Book 8 p. 217 r. 3, `#A2434`): `24 × 16` in. ($\Delta = 0.24\ \mathrm{cm}$), Parke-Bernet `Nov 21, 1941` ($100) → `Geo. M. Adams` `Nov 1941` ($110, f. 316, `Paid`) |
| Unlinked Getty → NGA records (`Present Loc` blank) | `19` | Sub-centimetre match ($\Delta \le 1.0\ \mathrm{cm}$), non-generic title match, buyer corroborated in NGA provenance, sitter deduplicated |
| Unlinked Getty → Met records (`Present Loc` blank) | `20` | Sub-centimetre match ($\Delta \le 1.0\ \mathrm{cm}$), non-generic title match, buyer corroborated in Met donor credit line |
| Overall dimensional residual (`n = 40`) | Median `0.34 cm` | Max `1.00 cm` (`verified_linkages.csv`) |
| Documented negative-control rejections | `4` | Gainsborough `K-24107` (`1970.17.119`), Troyon `K-12526` (no ink dims on `FL4155675.jpg`), Seurat `K-27497`/`K-26605` (multi-sketch ambiguity), Stuart companion cross-pairs |

## Reproducibility
- Run `python3 verify_knoedler_bridges.py` (read-only, zero external network dependencies; validates all 40 linkages, exact imperial-to-metric residuals, deduplication, and counts).
- Run `python3 make_fig1_svg.py` to regenerate `FIG1_knoedler_provenance.svg` deterministically.
- Run `shasum -a 256 -c SHA256SUMS` to verify package integrity.
