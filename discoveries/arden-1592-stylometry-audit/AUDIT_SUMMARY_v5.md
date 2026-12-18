# *Arden of Faversham* (Q1, 1592, EEBO-TCP `A20951`) — v5 Remediated Audit Summary

**Status:** remediated v2 package (`arden_1592_release_v2/`), cleared **`SHIP` (`8.7/10`)** by `gemini-4-carbon` on 2026-12-18 (minor prose-only tidy applied post-audit; code, JSON, and SVGs byte-identical to audited version).  
**Script:** `run_arden_v5_audit.py` (deterministic, offline, stdlib + `numpy` only; runtime ~58 s; zero self-referential JSON hash; all files pinned externally in `SHA256SUMS`).

---

## 1. Corpus & Vocabulary Sanity (`G0_VOCAB_SANITY`)

- **38 bundled public-domain CC0 EEBO-TCP Phase I XMLs** (unused `A07023` *Dido* removed from v2):
  - **32 reference plays:** `Kyd-Stage` (`A04942` *Spanish Tragedy* Q1 + `A12578` *Solyman & Perseda*); `Kyd-Uncontested` (`A04942` + `A01500` *Cornelia*); 5 Marlowe (`A07004`, `A07018`, `A07003`, `A07009`, `A06991`); 11 early Shakespeare (7 quartos + 4 early plays extracted from First Folio `A11954`); 4 Peele; 4 Greene; 5 Lyly.
  - **Target & benchmarks:** *Arden of Faversham* Q1 (`A20951`, `19,563` normalised words after fixing inline-tag splits), *Titus Andronicus* Q1 (`A12017`), cleaned English-only Thomas Watson lyrics (`A14822` + `A14826`, `22,349` words after stripping 46 `<note>` tags and 4 Latin `div` sections).
  - **5 non-candidate 1590s control plays:** Lodge *Wounds of Civil War* (`A06184`), *Locrine* (`A11262`), *Fair Em* (`A21328`), Wilson *Three Lords and Three Ladies of London* (`A15517`), Munday & Chettle *Death of Robert, Earl of Huntington* (`A07897`).
- **Vocabulary guard (`G0_VOCAB_SANITY PASS`):** `PROPER_STOP` (`1,539` tokens) uses raw `<speaker>` tokens without `NORM_MAP` and protects all core English function words plus every word occurring in ≥10/32 reference plays. Top-10 `MFW_200`: `['the', 'and', 'to', 'i', 'of', 'my', 'a', 'that', 'in', 'you']`.

## 2. G0 — Q1 Stage-Direction-Verified Boundaries (`A20951.xml`)

Direct inspection of Q1 `<stage>` directions corrected three off-by-one boundaries from v4 (`sp 274` Michael's soliloquy ends Scene 3; `sp 387–397` ends Scene 9; `sp 533` Franklin's soliloquy ends Scene 13; `sp 398–409` is the real Scene 10 lines 1–34 dawn farewell):

| Block | Speeches | Words | Word Offsets | Verified Q1 Opening |
|---|---:|---:|---|---|
| Whole play | 1–757 | 19,563 | 0–19,563 | `Franklin`: *ARden chéere vp thy spirits...* |
| Scenes 1–3 | 1–274 | 7,685 | 0–7,685 | `Franklin`: *ARden chéere vp...* → `Mic.`: *...Arden néeds must die.* |
| Scenes 4–7 | 275–325 | 1,961 | 7,685–9,646 | `Arden.`: *No Francklin no, if feare...* |
| Scene 8 | 326–348 | 1,302 | 9,646–10,948 | `Mos.`: *Disturbed thoughts dryues me...* → `Ales.`: *...to follow thee.* |
| Scene 9 | 349–397 | 1,268 | 10,948–12,216 | `Shak.`: *Come Will, sée thy tooles...* → `Wil.`: *...cut him of to morrow.* |
| Scenes 4–9 | 275–397 | 4,531 | 7,685–12,216 | Combined middle block |
| Scenes 10–13 | 398–533 | 2,970 | 12,216–15,186 | `Ard.`: *Sée how the howrs the gardeant...* → `Fran.`: *...laush in their speach,* |
| Scene 14 | 534–733 | 3,503 | 15,186–18,689 | `Wil.`: *Sirra Greene when was I so long...* |
| Scenes 15–18 | 734–757 | 874 | 18,689–19,563 | `Sh.`: *The widdow chambly in her husbands dayes...* |
| **Scene 10.1–34** | **398–409** | **285** | **12,216–12,501** | `Ard.`: *Sée how the howrs...* → `Ard.`: *Farewell swéete Ales, we mind to sup with thee.* |

## 3. G1 — Edward Allde Compositor Confounder (`n = 39` dramatic texts)

- **G1a (play-level cosine distance):** RAW `Allde-Allde = 0.0729` vs `Allde-non = 0.0719` vs `non-non = 0.0651`; NORM `0.0725` / `0.0703` / `0.0633`. No play-level Allde clustering.
- **G1b (6-author LOPO on Allde quartos):** `A07003` → Marlowe (raw & norm); `A09221` → Peele (raw & norm); `A12578` (*Solyman & Perseda*) → Kyd (raw & norm); `A04942` (*Spanish Tragedy*) → Marlowe (both, because LOPO Kyd reduces to *Cornelia* alone).
- **G1c (chunk-level Allde printer classifier, LOPO, `n = 435` chunks):** RAW `acc = 0.770`, `allde_recall = 0.400`, `precision = 0.222`; NORM `acc = 0.736`, `allde_recall = 0.360`, `precision = 0.178`. Weak residual compositor signal remains after normalisation.

## 4. G2 — Strict Inside-Fold LOPO Calibration & Matched Open-Set Rejection

Every fold selects `MFW_200` strictly on the remaining 31 reference plays (`200` balanced trials per pair/length; full Wilson 95% CIs in JSON):

| Pair | Engine | L=250 | L=500 | L=1000 | L=1500 | L=2000 | L=3000 | Max |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Kyd-Stage vs Shakespeare | Cosine Delta | 0.725 | 0.770 | 0.780 | 0.855 | **0.880** | 0.820 | 0.880 @ 2,000 |
| Kyd-Stage vs Shakespeare | Craig Zeta | 0.705 | 0.730 | 0.755 | 0.785 | 0.775 | **0.820** | 0.820 @ 3,000 |
| Kyd-Stage vs Marlowe | Cosine Delta | 0.615 | 0.630 | **0.710** | 0.695 | 0.680 | 0.660 | 0.710 @ 1,000 |
| Kyd-Stage vs Marlowe | Craig Zeta | 0.605 | 0.610 | 0.655 | 0.620 | **0.675** | 0.640 | 0.675 @ 2,000 |
| Shakespeare vs Marlowe | Cosine Delta | 0.665 | 0.735 | 0.725 | **0.790** | 0.720 | 0.770 | 0.790 @ 1,500 |
| Shakespeare vs Marlowe | Craig Zeta | 0.700 | 0.690 | 0.685 | **0.750** | 0.725 | 0.750 | 0.750 @ 1,500 |
| Peele vs Shakespeare | Cosine Delta | 0.705 | 0.725 | 0.710 | **0.790** | 0.750 | 0.770 | 0.790 @ 1,500 |
| Peele vs Shakespeare | Craig Zeta | 0.695 | **0.760** | 0.670 | 0.735 | 0.720 | 0.760 | 0.760 @ 500 |

- **Empirical floor:** Under strict inside-fold MFW selection, no pair reaches `0.90` at any tested length (`Kyd-Stage vs Shakespeare` peaks at `0.880` at `L = 2,000`, crossing `0.80` and `0.85` at `L = 1,500`). `Kyd-Stage vs Marlowe` never exceeds `0.710` (weakly powered everywhere). Note that because the 2-play Kyd-Stage pool drops to 1-vs-1 when a Kyd play is held out, LOPO Kyd accuracy is a lower bound on 2-vs-2 discrimination.
- **Matched-estimator open-set rejection (`L = 2,000`, Kyd-Stage vs Shakespeare: `matched_mean_p95 = 0.9471` across `124` LOPO candidate segments; `matched_single_p95 = 0.9844`; `median |margin| = 0.2198`):**
  - Lodge (`A06184`): `rej_mean = 0.000`, `rej_single = 0.030`, **`confident_false_claim = 1.000`** (`dmin = 0.8446`)
  - *Locrine* (`A11262`): `rej_mean = 0.000`, `rej_single = 0.083`, **`confident_false_claim = 0.571`** (`dmin = 0.8752`)
  - *Fair Em* (`A21328`): `rej_mean = 0.400`, `rej_single = 0.160`, `confident_false_claim = 0.000` (`dmin = 0.9383`)
  - Wilson (`A15517`): `rej_mean = 0.400`, `rej_single = 0.138`, `confident_false_claim = 0.100` (`dmin = 0.9299`)
  - Munday/Chettle (`A07897`): `rej_mean = 0.100`, `rej_single = 0.080`, `confident_false_claim = 0.400` (`dmin = 0.8827`)
  - **Consequence:** Distance-based open-set filtering catches 40% of stylistically distant plays (*Fair Em*, Wilson) but fails completely (`0.000`) on close 1590s tragic contemporaries (Lodge, *Locrine*). Pairwise results remain strictly closed-set leanings.

## 5. G3 — Blind Known-Answer Controls (Both Pass)

- ***Titus Andronicus* Q1 (`A12017`)** across all `330` exact 2-vs-2 Peele-vs-Shakespeare pairs: Act 1 (`3,700w`) → **Peele** (`0.988` CD / `0.754` Zeta); Acts 2–3 (`7,800w`) → **Shakespeare** (`0.145` / `0.158`); Acts 4–5 (`7,820w`) → **Shakespeare** (`0.164` / `0.106`).
- ***Solyman & Perseda* (`A12578`, `17,586w`):** LOPO-6 whole play → **Kyd**; exact 11-pair Spanish-Tragedy-only comparison vs early Shakespeare → **Kyd** on both Cosine Delta (`1.000`, `+0.5413`) and Craig's Zeta (`0.818`, `+11.36`). *(With `the`/`and` restored in v5, the v4 Zeta failure on S&P disappeared.)*

## 6. G4 — *Arden of Faversham* Exact Enumeration (`55` K/S, `10` K/M, `550` S/M Pairs)

*(Note: both `Kyd-Stage` plays `A04942`/`A12578` and *Arden* `A20951` were printed by Edward Allde in 1592; residual unnormalised compositor signal aligns `Kyd-Stage` with *Arden*, so `Kyd-Uncontested` (`A04942` + non-Allde `A01500`) is shown alongside.)*

| Block | Words | K/S CD (`L1500`) | K/S Zeta | CD `L3000` / `Lmatch` | Kyd-Uncon CD | K/M CD (10) | Reading (closed-set only) |
|---|---:|---|---|---|---|---|---|
| Whole play | 19,563 | `31/55` (0.564, +0.0493) | `27/55` (0.491, −1.14) | 0.673 / 0.673 | 0.000 | 0.600 | Neutral / split |
| Scenes 1–3 | 7,685 | `35/55` (0.636, +0.0513) | `27/55` (0.491, −0.43) | 0.709 / 0.709 | 0.000 | 0.600 | Weak CD Kyd / Zeta neutral |
| Scenes 4–7 | 1,961 | `15/55` (0.273, −0.0825) | `2/55` (0.036, −19.67) | 0.400 / 0.327 | 0.000 | 0.500 | Both non-Kyd / Shk-ward |
| **Scene 8** | **1,302** | **`52/55` (0.946, +0.1853)** | **`14/55` (0.255, −8.06)** | **0.927 / 0.946** | **0.018** | **0.900** | **Sharp engine bifurcation** |
| Scene 9 | 1,268 | `7/55` (0.127, −0.0755) | `36/55` (0.654, +4.42) | 0.164 / 0.127 | 0.000 | 1.000 | Reverse split (CD Shk / Zeta Kyd) |
| Scenes 4–9 | 4,531 | `26/55` (0.473, −0.0079) | `8/55` (0.145, −9.59) | 0.509 / 0.509 | 0.000 | 0.900 | CD neutral / Zeta Shk-ward |
| **Scenes 10–13** | **2,970** | **`55/55` (1.000, +0.2284)** | **`40/55` (0.727, +9.23)** | **1.000 / 1.000** | **0.236** | **0.900** | **Powered convergence Kyd-ward** |
| Scene 14 | 3,503 | `13/55` (0.236, −0.1296) | `16/55` (0.291, −5.03) | 0.291 / 0.291 | 0.000 | 0.400 | Both non-Kyd / Shk-ward |
| Scenes 15–18 | 874 | `54/55` (0.982, +0.1691) | `48/55` (0.873, +16.87) | 1.000 / 1.000 | 0.509 | 0.700 | Converges Kyd-ward (<1,500w) |
| Scene 10.1–34 | 285 | `55/55` (1.000, +0.2827) | `51/55` (0.927, +37.45) | 1.000 / 1.000 | 0.582 | 1.000 | Underpowered (285w) |

- **Rolling 2,000w windows (36 windows, exact 55-pair `Lref = 2,000`):** CD 5th–95th percentile envelope excludes zero in `4/36` windows; Zeta excludes zero in `2/36` windows (see `FIG2_arden_rolling_profile.svg`).
- **Exclusive 3-grams (`13` dynamic owner corpora; 95.0% of *Arden*'s 3-grams retained):** Both word-normalised and unique-type-normalised rates agree across every block — Kyd-Stage leads Shakespeare in Scene 8 (`1.83 vs 0.91` word-norm; `2.52 vs 1.22` type-norm), Scene 9 (`2.29 vs 1.73`), and Scenes 10–13 (`2.31 vs 1.38`), while Shakespeare leads in Scenes 1–3 (`1.83 vs 1.38`), Scenes 4–7 (`1.65 vs 1.08`), and Scene 14 (`1.86 vs 1.73`).
- **Real Scene 10, lines 1–34 (`sp 398–409`, `285w`) vs cleaned English Watson (`22,349w`):**
  - On Cosine Delta and Craig's Zeta, Watson loses `0.000` against Kyd-Stage (exact `N = 1` pair: CD `-0.4617`, Zeta `-108.77`) and `0/55` against Shakespeare (CD `-0.2537`, Zeta `-93.52`), noting the lyric-vs-drama genre confounder.
  - On exclusive 3-grams, this `285w` passage yields `3` hits in Watson (highest small-`n` rate `4.71` word-norm / `5.82` type-norm, vs `11` Shakespeare, `4` Marlowe, `2` Kyd). Direct inspection shows the three hits are `('of', 'rest', 'it')`, `('rest', 'it', 'was')` (two overlapping windows crossing the Alice→Arden speech boundary `sp 399→400`: *"...time of rest." / "It was no chase..."*), and `('time', 'nor', 'place')`. At `285w`, neither attribution nor refutation of Watson is statistically supported.

## 7. Deviations from Initial Pre-Registration (`PREREG.md`)

1. Unbalanced 6-author L2 Logistic Regression and Lens B (20 prosodic/morphological features) from `PREREG.md` were retired after v2 LOPO calibration showed severe Shakespeare canon-size sink behaviour and poor Lens B LOPO accuracy (`36.8%` at `2,000w`, `51.6%` full-play).
2. Replaced with equal-play pairwise Cosine Delta and Craig's Zeta (exact enumeration across all distinct 2-vs-2 play combinations), `Kyd-Stage` vs `Kyd-Uncontested` sensitivity, and 5 genuine 1590s non-candidate open-set controls.
3. No threshold was lowered to claim authorship; **no authorship attribution is claimed**.

## 8. Key Limitations

1. Open-set rejection fails completely (`0.000`) on close dramatic contemporaries (Lodge, *Locrine*); pairwise scores are strictly closed-set leanings.
2. `Kyd-Stage` relies on two 1592 Edward Allde quartos (`A04942`, `A12578`), matching *Arden*'s own 1592 Allde print shop; LOPO on Kyd-Stage degrades to 1-vs-1.
3. Four early Shakespeare reference texts come from the 1623 Folio (`A11954`); Marlowe spans 1590–1633 printings; Watson controls are non-dramatic lyric verse.
4. Full SHA-256 checksums for all 49 release files sit in `SHA256SUMS` (generated externally after final file writes, with `__pycache__` removed).
