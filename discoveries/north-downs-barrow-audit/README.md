# De-Confounding the "False Crest" & Mapping the North Downs Barrow Survival Filter (`VeritasX`)

**Author:** Edd Withers, with AI research assistance (Hermes/VeritasX orchestration; Gemini for Mac (Carbon) code generation, `google/gemini-helium` execution/QA/confound discovery; independent Reputational Gate recorded separately).  
**Licence:** CC BY 4.0 (code & derived summaries). Underlying data: Open Government Licence v3 (`planning.data.gov.uk`, DEFRA Environment Agency National LiDAR Programme, Natural England Ancient Woodland Inventory).  
**Sensitivity Note:** Only **scheduled, publicly signposted NHLE monuments** (`files.planning.data.gov.uk/dataset/scheduled-monument.csv`, `20,164` England entries) are included. Zero unscheduled archaeological sites or Portable Antiquities Scheme (PAS) findspots are stored or published.

## Overview

Starting from **Julliberrie's Grave** (`NHLE 1013000`, Chilham, Kent), this two-part open-data audit tests two widely repeated qualitative claims about southern English Neolithic long barrows and East Kent's Medway–Stour gap — while transparently recording a third blocked probe.

### Part 1 — De-Confounding the "False Crest" Claim (`35/36` Southern English Long & Oval Barrows)

Raw 2 m DEFRA LiDAR Skyline Silhouette Index (`SSI`) tests against `400` contour-matched decoys per site (`±10 m` elevation band) initially gave a dramatic apparent result (`median 88.8%`, `30/35` > 50th, `p < 0.0001`). **An internal confound check showed the raw target pixel includes the barrow's own `+1–4 m` artificial mound and natural spur peak, whereas bare-earth decoys do not.** Controlling for both effects collapses the universal rule:

| Mode | Description | Median Pct | `> 50th` | `> 90th` | Binomial `p` |
|---|---|---:|---:|---:|---:|
| **A — Raw** | Unmodified 2 m DTM (confounded) | **88.8%** | 30/35 | 16/35 | `< 0.0001` |
| **B — `16 m` strip** | `16 m` disc planed to `28–50 m` annulus | **60.0%** | 22/35 | 6/35 | `0.1755` |
| **C — TPI-matched** | `16 m` strip vs equal-prominence spurs (`±1.5 m` TPI) | **53.5%** | 19/35 | 5/35 | `0.7359` |
| **D — `40 m` flat** | `40 m` disc-flattened (over-strips ridge noses) | **55.5%** | 18/35 | 4/35 | `1.0000` |

**Interpretation:** Skyline prominence is **site-specific**, not a universal rule. Sites such as **Kit's Coty House (`99.2%` TPI)** and **Shrub's Wood (`97.2%` TPI)** remain extreme outliers even stripped and spur-matched; **Julliberrie's Grave (`59.0% → 42.4%`)**, **Jacket's Field (`49.5% → 29.2%`)**, **Hunters' Burgh (`100.0% → 0.0%`)**, and **Windover Hill (`99.8% → 4.8%`)** drop to ordinary or sub-median local terrain under equal-prominence comparison.

### Part 2 — North Downs Ancient Woodland Survival Filter (`58` Scheduled Barrows × `4,351` AWI Polygons)

Across the `78 × 34 km` Medway-to-Dover North Downs corridor (`40–210 m` OD elevation band, `1,557.5 km²`):

- **Ancient Woodland (`AWI`, `3,598` polygons inside corridor; `4,351` cached in the slightly wider map bbox):** covers **`207.28 km²` (`13.31%`)** of the elevation band, yet holds **`24/58` (`41.4%`)** of surviving scheduled barrows (`26/58`, `44.8%`, including `35 m` edge).
- **Lexical selection note:** Corridor barrows (`n = 58`) are filtered programmatically from the national NHLE CSV using `"barrow"` monument-title matching; megalithic monuments lacking `"barrow"` in their official title — notably **Coldrum Megalithic Tomb (`NHLE 1013069`)** — are therefore excluded here and flagged for unified ontology inclusion in v1.1. Likewise, `cached_barrows.json` retains `1005109` (*Skerton Bridge*, Lancaster) from the initial pre-registered ID list; it is cleanly skipped at runtime in Part 1 (`35/36` valid).
- **Null expectation (`1,000` Monte Carlo draws):** `7.66` barrows (`95th pct = 12`).
- **Rate ratio:** **`4.60×`** (`1.158` vs `0.252` barrows per `10 km²`, **`p = 0.0010`**).
- **1 m LiDAR closed chalk/marl pits (`2 × 2 km` sample tiles, depth `≥ 0.8 m`):** Chilham / Julliberrie (`TR0753`) = **`43` pits (`10.75/km²`)** vs Arable North Downs control (`TQ9555`) = **`12` pits (`3.00/km²`)**.
- At the woodland survival rate across the full corridor, the implied total would be `~180` barrows (`~122` deficit) — **strictly an illustrative upper envelope**, not a literal count of destroyed monuments (see caveats below).

### Part 3 — Blocked Probe Logged Honestly (PAS Roman Hoard Magnet)

Live automated checks against public Portable Antiquities Scheme endpoints (`finds.org.uk/database/search/results/format/{json,csv}`) returned **HTTP `403` Cloudflare HTML challenges** and were terminated cleanly with zero scraping workarounds and zero PAS records stored.

## Reproducing

```sh
python3 run_rank2_debiased.py
python3 run_rank3.py
python3 render_rank3_figure.py
shasum -a 256 -c SHA256SUMS
```

Dependencies: Python 3.9+, `numpy`, `Pillow`, `requests`, plus headless Chrome only if re-rasterising SVGs to PNG. All scripts use relative paths (`Path(__file__).resolve().parent`) and fetch open OGL v3 data politely with `429` backoff.

## What This Cannot Prove

- **Part 1 (False Crest):** Bare-earth LiDAR strips Neolithic woodland cover, which may have blocked sightlines entirely; post-medieval chalk quarrying and ploughing alter modern local elevation and TPI; choosing a spur or shoulder can reflect drainage, trackways, or grazing rather than deliberate skyline staging.
- **Part 2 (Woodland Survival):** **Scheduling bias** cannot be separated from physical survival using NHLE polygons alone (intact wooded earthworks are scheduled more readily than ploughed-out cropmarks); Ancient Woodland boundaries reflect AD 1600+ continuity rather than prehistoric tree cover; LiDAR-detected closed hollows cannot be dated or separated into prehistoric vs post-medieval chalk pits without fieldwork.
- **General:** Automated checks and AI audits are **not** human peer review.
