# CLAIM — Calibration, Custody-Overlap Disproof & Reciprocal Tattoo Networks in Scotland Yard's MEPO 6 Register (1881–1925)

- **Status:** `VERIFIED EMPIRICAL CALIBRATION + TWO CUSTODY-VERIFIED RECIPROCAL TATTOO NETWORKS (ZERO UNVERIFIED ALIASES CLAIMED)`
- **Author:** Edd Withers (`ORCID: 0009-0003-1069-2928`, with AI research assistance acknowledged)
- **Licence:** **CC BY-NC 4.0** (derived archival extracts & prose, matching upstream Digital Panopticon / Sheffield ORDA licence) + **MIT** (original Python scripts); see `LICENSE`.
- **Honest negative on unrecorded aliases:** Zero unrecorded MEPO 6 criminal aliases are claimed; every apparent automated match was disproved via raw Scotland Yard `aliases`/`officeNo` kill-checks or mathematical custody-overlap intervals — uncovering two custody-verified reciprocal `Initial. Surname` prison tattoo networks instead.

## Summary of Verified Evidence (`verify_mepo6_network.py`)

| Finding | Verified Quantitative Result | Primary Source |
|---|---|---|
| Gate G4 calibration (`241,207` total exams / `193,460` `life_id`s; `74,309` parsed tattooed exams / `57,032` convicts) | `7.4%` recall (`74/1,000` at $\ge 4$ shared features), `55.0%` zero-shared, **`3.3%`** strict single-limb unilateral left/right flip (`6.2%` raw opposite-side match), `0 / 9,127` random null FPR | Recomputed from `gate_g4_known_pairs_fixture.json` (`convict_descriptions.csv`, CC BY-NC 4.0) |
| Reciprocal `Initial. Surname` dyad #1 (North London — sole dyad under strict rare-surname filter, `<=5` individuals, across `135,996` MEPO 6 rows) | **Harry Warrick (`1407-00`, Holloway addr.) ↔ Alfred Henry L. Balfour (`1729` [`1729-96`] / `568-00`, Wood Green addr.)** — `"A. BALFOUR"` (1900, 1908) ↔ `"V. H. WARRICK"` / `"H. WARWICK"` (1896, 1900); **`236`** inclusive custody-overlap days (1899–1900) | `primary_mepo6_records.csv` (`rhc36460/50603/51385/82731`) |
| Custody-overlap disproof (Warrick `1407-00` vs William Jennings / John Field `319-02`, sharing `"W. JENNINGS"` & `"W. SALMON"`, 4/135,996) | **Three independent inclusive overlaps: `388` d** (1901–02, Parkhurst vs W. Scrubs), **`376` d** (1907–08, Parkhurst vs Dartmoor), **`364` d** (1908–09, Wakefield vs Dartmoor); invariant under adversarial `MM-DD-YY` swapping (`>= 201` d) | `rhc65721`, `rhc82731`, `rhc103446` vs `rhc57262`, `rhc88841` |
| Fourth North London member (Henry Oliver Newton `2239-07`, Paddington addr.) | Bears `"H. WARRICK"` & `"L. FIELD"`; **`456` d** overlap with Warrick & **`324` d** with Jennings (`>= 149` d under `MM-DD-YY`) | `rhc82127` |
| Reciprocal `Initial. Surname` dyad #2 (Manchester — uncovered when lifting common-surname filter, `<=25` components) | **Walter Connor / William Thompson (`2301-02`) ↔ William Mills (`991-07`)** — `"W. MILLS"` (1903) ↔ `"W. CONNOR"` (1910); **`108`** inclusive overlap days (Nottingham vs Manchester, 1910) | `rhc62993`, `rhc94534`, `rhc79486`, `rhc97391` |
| Additional failure modes documented (`3` classes) | DP `life_id` splits on known SY aliases (`rhc52436/57877`, `rhc49915/59586`, `rhc47941/56805`), `officeNo 180-98` collision (`rhc42529/77519`), 1887 Smith–Kilrain boxing trap (with pre-1896 trades preserved), 1827 Baker/Clarke `"WB 1826"` Van Diemen's Land anomaly | `primary_mepo6_records.csv`, `fas_baker_clarke_anomaly.csv` |

## Reproducibility
- Run `python3 verify_mepo6_network.py` (pure Python 3 stdlib, read-only; verifies all 30 verbatim MEPO 6 rows, both reciprocal dyads, all 7 inclusive custody overlaps + `MM-DD-YY` bounds, and independently recomputes Gate G4 from `gate_g4_known_pairs_fixture.json`).
- Run `python3 make_fig1_svg.py` to regenerate `FIG1_mepo6_tattoo_network.svg` byte-for-byte.
- Run `shasum -a 256 -c SHA256SUMS` to verify package integrity.
