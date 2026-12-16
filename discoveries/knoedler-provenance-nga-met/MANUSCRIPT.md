# Cross-Archive Provenance Linking of the Getty Knoedler Stock Books (1848–1971) to the National Gallery of Art and Metropolitan Museum of Art: One Primary-Ink-Verified Missing Provenance Bridge (`NGA 1963.1.1`) and 39 Unlinked Getty Records

**Edd Withers**$^{1}$ ([ORCID: 0009-0003-1069-2928](https://orcid.org/0009-0003-1069-2928))  
$^{1}$Independent Researcher, United Kingdom  

**Target:** Zenodo open-data archive ([doi:10.5281/zenodo.25307899](https://doi.org/10.5281/zenodo.25307899)) + curatorial correction submission to NGA & Getty Provenance Index  
**Date:** 2026 December 16  

---

## Abstract

Open-access provenance datasets from the Getty Research Institute (Knoedler Gallery Stock Books, `40,253` entries, 1848–1971), the National Gallery of Art (`4,452` paintings), and the Metropolitan Museum of Art (`10,528` paintings) contain thousands of shared works whose cross-archive links remain unpopulated. Using a deterministic matcher combining artist surname, sub-centimetre dimensional agreement ($\Delta \le 1.0\ \mathrm{cm}$ after converting historic imperial inches to centimetres), title-token overlap, and explicit collector-surname corroboration — followed by manual sitter deduplication and direct visual inspection of original Getty IIIF stock-book scans — I verify **40 unlinked Getty Knoedler records** (`Present Loc Inst` blank in Getty's CSV; median $\Delta = 0.34\ \mathrm{cm}$): **20** paintings at the Metropolitan Museum of Art and **20** at the National Gallery of Art. One NGA match fills an undocumented 8-year gap in the museum's published provenance: **Alphonse Legros, *Hampstead Heath* (`NGA 1963.1.1`)**, which original 1941 ink in Knoedler Painting Stock Book 8 (`K-29203`, `#A2434`, p. 217, r. 3) shows Knoedler purchased from Parke-Bernet Galleries on 21 November 1941 ($100) and sold the same month to George Matthew Adams ($110; $\Delta = 0.24\ \mathrm{cm}$). I also document four negative-control rejections demonstrating why accession guards and primary-ink checks are essential to prevent false provenance conflicts.

---

## 1. Method & Corroborator-Stacked Matching

Only a tiny fraction of Getty's `40,253` Knoedler stock-book rows carry populated museum accession links in the open CSV (`Present Loc Inst`). To identify verifiable cross-archive links without inflating false positives on generic titles (*Landscape*, *Portrait of a Lady*), I restricted candidate matching to rows where Getty's `Present Loc Inst` field is blank and enforced four simultaneous constraints:

1. **Exact artist surname match** against normalised authority names;
2. **Sub-centimetre dimensional agreement** ($\max(|\Delta H|, |\Delta W|) \le 1.0\ \mathrm{cm}$, allowing portrait/landscape axis transposition between historic inch entries multiplied by $2.54$ and modern museum overall dimensions);
3. **Non-generic title-token overlap** ($\ge 1$ shared rare token); and
4. **Independent collector corroboration**, requiring the buyer's rare surname from the Knoedler ledger to appear explicitly in the museum's published provenance text (NGA) or credit line (Met).

All automated matches were then manually audited for companion-portrait cross-pairs, multi-version sketches, and conflicting accession annotations, and primary-source Getty IIIF scans were inspected directly for every candidate missing from NGA's published provenance.

---

## 2. Primary-Ink-Verified Missing Provenance Bridge: Alphonse Legros, *Hampstead Heath* (`NGA 1963.1.1`)

The National Gallery of Art's published provenance for Alphonse Legros's oil on canvas *Hampstead Heath* (`1963.1.1`, object `46439`; overall `40.4 × 61.1 cm`, `15 7/8 × 24 1/16 in.`) currently reads:

> *(A. Luscombe Carroll [The Carroll Galleries], London); (sale, American Art Association–Anderson Galleries, New York, 10–11 May 1933, no. 137). George Matthew Adams [1878–1962], New York; bequest 1963 to NGA.*

Neither **Parke-Bernet Galleries** nor **M. Knoedler & Co.** nor the **1941** acquisition date appears in NGA's published record, and Getty's Knoedler record `K-29203` carries no present-location link. Direct visual inspection of the full-resolution (3,000 px) Getty archival scan of **Knoedler Painting Stock Book 8, page 217, row 3** (`http://hdl.handle.net/10020/2012m54_fl4156595`; IIIF `FL4156595.jpg`) confirms the original 1941 handwritten entry verbatim:

- **Stock number:** `A2434` (`PI Record No. K-29203`)
- **Artist & Title:** `A. Legros` — *Hampstead Heath*
- **Dimensions:** `24 × 16` inches (`60.96 × 40.64 cm` — matching NGA's `40.4 × 61.1 cm` to within **$0.24\ \mathrm{cm}$** / $2.4\ \mathrm{mm}$)
- **Purchase:** Bought from **Parke-Bernet Galleries Inc.** on **21 November 1941** for **$100**
- **Sale:** Sold **November 1941** (same month) to **Geo. M. Adams** (folio `316`) for **$110** (annotated *"Paid"* in red ink).

Together, the artist, title, $2.4\ \mathrm{mm}$ dimensional match, exact collector identity (`George Matthew Adams`, who bequeathed the canvas to NGA in 1963), and chronological fit cleanly bridge the 8-year gap between May 1933 and Adams's ownership (Figure 1a). No prior online citation linking `NGA 1963.1.1` to Knoedler `#A2434` was found.

---

## 3. 39 Verified Unlinked Getty Museum Records & Negative-Control Audit

Across the full 1848–1971 Knoedler stock books, the same sub-centimetre + collector-corroborated protocol verified **39 additional unlinked Getty rows** (`Present Loc Inst` blank in Getty's open CSV, bundled in `verified_linkages.csv`; median $\Delta = 0.34\ \mathrm{cm}$, Figure 1b):

- **19 National Gallery of Art paintings** where NGA's provenance already cites Knoedler, enabling exact record linkage back into the Getty Provenance Index (e.g., Berthe Morisot *Girl in a Boat with Geese*, `1970.17.50`, `K-34385`, $\Delta = 0.01\ \mathrm{cm}$; Winslow Homer *Sketch of a Cottage Yard*, `2014.136.83`, `K-32385`, $\Delta = 0.04\ \mathrm{cm}$; Claude Monet *The Cradle*, `1983.1.25`, `K-37399`, $\Delta = 0.10\ \mathrm{cm}$; Gilbert Stuart's companion portraits of Robert and Henrietta Liston, `1957.10.1` / `1960.12.1`, `K-22657` / `K-22658`).
- **20 Metropolitan Museum of Art paintings** matched via exact dimensions and buyer-matched donor credit lines (`Harkness`, `Lehman`, `Donahue`, `Vietor`, `Annenberg`, `Clyde`, `Payson`, `Wrightsman`, `Clark`, `Hines`), including Rembrandt *Portrait of Gerard de Lairesse* (`1975.1.140`, `K-30725`, $\Delta = 0.31\ \mathrm{cm}$), Pissarro *The Boulevard Montmartre on a Winter Morning* (`60.174`, `K-36028`, $\Delta = 0.03\ \mathrm{cm}$), Romney *Emily Bertie Pott* (`58.102.2`, `K-28427`, $\Delta = 0.03\ \mathrm{cm}$), Seurat *Circus Sideshow* (`61.101.17`, `K-27656`, $\Delta = 0.63\ \mathrm{cm}$), and Manet *The Monet Family in Their Garden at Argenteuil* (`1976.201.14`, `K-37243`, $\Delta = 0.67\ \mathrm{cm}$). *(Caveat: the Met's open CSV provides credit lines rather than full provenance prose; accordingly, these 20 rows are claimed strictly as unlinked Getty↔Met object linkages rather than missing Met provenance.)*

Equally important, **four automated false-positive / ambiguous leads were explicitly rejected** (`negative_controls.json`), illustrating common pitfalls of blind provenance mining:
1. **Thomas Gainsborough (`K-24107`):** An apparent 1921–1922 Knoedler/Mellon conflict against `NGA 1937.1.93` (*Georgiana, Duchess of Devonshire*) dissolved upon checking Getty's `Present Loc Acc = 1970.17.119` (a different NGA portrait, now attributed to Gainsborough Dupont).
2. **Constant Troyon (`K-12526`, Stock Book 5, p. 8, r. 16):** Getty's tentative `"possibly"` link to `NGA 2014.136.50` (*Landscape with Figures*) was tested on the original 1899 IIIF scan (`FL4155675.jpg`), which contains **no handwritten dimensions** — leaving the match unresolvable from the stock book alone.
3. **Georges Seurat (`K-27497` / `K-26605`):** Although within $0.23$–$0.34\ \mathrm{cm}$ of `NGA 1970.17.81` (*Study for "La Grande Jatte"*), NGA provenance footnote [1] notes that Reid & Lefèvre handled multiple identical-size *croqueton* panels; excluded to avoid false assignment.
4. **Gilbert Stuart companion portraits (`K-22657`, `K-22658`, `K-24016`):** Same-size portraits acquired by the same collectors generated 3 cross-paired sitter mismatches, removed by manual sitter verification.

Finally, a parallel scan across all `43,755` Getty Goupil stock-book rows found **zero** verifiable missing NGA links (Goupil's CSV omits dimensions), and a cross-painting stock-number collision audit found **zero** cases of physical bilocation across NGA.

---

![Figure 1](FIG1_knoedler_provenance.svg)

**Figure 1.** **(a)** Provenance timeline of Alphonse Legros's *Hampstead Heath* (`NGA 1963.1.1`) showing the 8-year gap bridged by primary-ink verification of Getty Knoedler `K-29203` (`#A2434`, 21 November 1941, Parke-Bernet → M. Knoedler & Co. → Geo. M. Adams, `$110`, $\Delta = 0.24\ \mathrm{cm}$). **(b)** Distribution of maximum-axis dimensional residuals ($\Delta\mathrm{dim} \le 1.0\ \mathrm{cm}$, median $0.34\ \mathrm{cm}$) across all 40 verified unlinked Getty Knoedler records matched to NGA and the Met.

---

## Acknowledgements & Data Availability

Uses open-access data from the Getty Provenance Index (Knoedler & Goupil Stock Books), the National Gallery of Art Open Data Program, and the Metropolitan Museum of Art Open Access Initiative. Automated scripting, matching, and verification used AI research assistance (Hermes/VeritasX; Gemini 4 Neon, Gemini 4 Carbon). Every count, dimensional conversion, and plot is deterministically reproduced by `verify_knoedler_bridges.py` and `make_fig1_svg.py` from `verified_linkages.csv` and `negative_controls.json` archived on Zenodo ([https://doi.org/10.5281/zenodo.25307899](https://doi.org/10.5281/zenodo.25307899)).
