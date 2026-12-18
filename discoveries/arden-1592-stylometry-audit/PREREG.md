# PREREG.md — *Arden of Faversham* (1592, Q1 `A20951`) Compositor-Deconfounded Adversarial Stylometry Audit

- **Frozen:** 2026-12-18 (prior to downloading `A20951.xml` or running any stylometric classifier on *Arden of Faversham*)
- **Target text:** *The Lamentable and True Tragedie of M. Arden of Feuersham in Kent* (`Q1 1592`, STC `733`, EEBO-TCP `A20951`, printed by Edward Allde for Edward White; public-domain CC0 TEI-XML).
- **Research question:** Does the 2026 sole-authorship attribution of *Arden of Faversham* to Thomas Kyd hold uniformly across the play after removing Edward Allde's 1592 print-shop orthography, or do specific dramatic segments — above all the central Alice–Mosby quarrel (Scene 8) and surrounding Scenes 4–9 — diverge robustly toward William Shakespeare, Christopher Marlowe, Thomas Watson, or an open-set other author?
- **Epistemic boundary ("What it cannot prove"):** Computational stylometry on early printed quartos cannot substitute for external archival proof of authorship. Short scenes (< empirical 90%-precision word-count floor) MUST be reported strictly as **`UNDERPOWERED — ABSTAIN`**, and any rare verbal echo between Kyd, Marlowe, and Watson is treated as potentially shared social/literary vocabulary (1591 Kyd–Marlowe shared chamber) rather than sole-author proof.

---

## 1. Pre-Registered Primary Corpus (All EEBO-TCP Public-Domain CC0 TEI-XML)
Dialogue extracted strictly from TEI `<sp>` nodes with `<speaker>`, `<stage>`, `<note>`, `<fw>`, and `<pb>` stripped (zero stage-direction or speech-prefix leakage!).

### Training / Reference Solo Plays (6 Contemporary Dramatic Authors, 1584–1600)
1. **Thomas Kyd (uncontested solo drama):**
   - `A04942` — *The Spanish Tragedy* (`1592`, Edward Allde for Edward White)
   - `A01500` — *Cornelia* (`1594`, James Roberts — non-Allde printer)
   - *(Note: `A12578` *Solyman and Perseda*, 1592, Edward Allde, is held out as a **disputed-Kyd benchmark** rather than mixed into uncontested training.)*
2. **Christopher Marlowe (uncontested solo drama):**
   - `A07004` — *Tamburlaine the Great* Parts 1 & 2 (`1590`)
   - `A07018` — *Edward the Second* (`1594`)
   - `A07003` — *The Massacre at Paris* (`1594`, Edward Allde for Edward White — **Printer Control #1**)
   - `A07009` — *Doctor Faustus* (`1604` A-text)
   - `A06991` — *The Jew of Malta* (`1633`; flagged as late quarto)
3. **William Shakespeare (early solo drama, 1591–1600):**
   - Quartos: `A11994` (*Richard II*, 1597), `A12001` (*Richard III*, 1597), `A68726` (*Love's Labour's Lost*, 1598), `A11989` (*A Midsummer Night's Dream*, 1600), `A68727` (*The Merchant of Venice*, 1600), `A11966` (*1 Henry IV*, 1598), `A11991` (*Much Ado About Nothing*, 1600)
   - First Folio (`A11954`, 1623) early solo plays without early Q1: *The Two Gentlemen of Verona*, *The Comedy of Errors*, *The Taming of the Shrew*, *King John*
4. **George Peele (solo drama):**
   - `A09224` (*Edward I*, 1593), `A09221` (*The Battle of Alcazar*, 1594 — **Edward Allde Printer Control #2**), `A09232` (*The Old Wives' Tale*, 1595), `A09228` (*David and Bethsabe*, 1599)
5. **Robert Greene (solo drama):**
   - `A02125` (*Orlando Furioso*, 1594), `A02127` (*Friar Bacon and Friar Bungay*, 1594), `A02168` (*James IV*, 1598), `A02091` (*Alphonsus*, 1599)
6. **John Lyly (solo drama):**
   - `A06583` (*Campaspe*, 1584), `A06589` (*Endymion*, 1591), `A06619` (*Gallathea*, 1592), `A06621` (*Midas*, 1592), `A06622` (*Mother Bombie*, 1594)

### Dedicated Controls & Special Benchmarks (NEVER mixed into solo training)
- **Known Co-Authored Drama Benchmark:** `A12017` (*Titus Andronicus*, Q1 1594 — scholarly consensus: Peele Act 1 + Shakespeare Acts 2–5, with minor disputes on 2.1/4.1). Must be split accurately by our scene/rolling pipeline BEFORE trusting *Arden*!
- **Disputed-Kyd Benchmark:** `A12578` (*Solyman and Perseda*, 1592, Edward Allde).
- **Thomas Watson Lyric Control:** `A14822` (*Hekatompathia*, 1582) & `A14826` (*The Tears of Fancie*, 1593) — non-dramatic lyric verse; tested separately for Scene 10.1–34 collocation/echo claims with explicit genre-mismatch caveat.

---

## 2. Four Pre-Registered Verification Gates
1. **Gate G1 — Edward Allde Compositor Confounder Audit:**
   Compare raw-quarto-spelling character/word models vs orthographically normalised (Early Modern `u/v`, `i/j`, `vv/w`, silent `-e`, `-ie/-y` normalisation) function-word & grammatical-bigram models on **Allde-printed non-Kyd plays** (`A07003` Marlowe *Massacre at Paris*, `A09221` Peele *Battle of Alcazar*). Quantify exact printer-pull shift toward Kyd (`A04942`) before and after normalisation.
2. **Gate G2 — 500-Trial Synthetic Chimeric Calibration & Power Floor:**
   Generate `500` synthetic spliced segments across block lengths `L ∈ {250, 500, 1000, 1500, 2000, 3000}` words drawn from held-out plays (strict leave-one-play-out cross-validation: NEVER test a play against itself!). Determine the empirical minimum word count `L_min` required for `≥ 90%` leave-one-play-out accuracy and calibrated `p_emp < 0.01`. Any *Arden* scene shorter than `L_min` MUST be marked **`UNDERPOWERED — ABSTAIN`**.
3. **Gate G3 — Known Co-Authored Blind Control (*Titus Andronicus*, `A12017`):**
   Run the frozen pipeline on *Titus Andronicus* Act 1 vs Acts 2–5 (leaving *Titus* out of training) to verify real-world sensitivity to 1590s dramatic co-authorship.
4. **Gate G4 — Dual-Lens Convergence & Open-Set Distance Check on *Arden of Faversham* (`A20951`):**
   - **Lens A (Lexical-Syntactic):** Normalised top-150 function words + grammatical 2-grams via **Cosine Delta (Evert et al. 2017)** AND **L2-regularised Logistic Regression** (strict leave-one-play-out calibrated).
   - **Lens B (Prosodic / Metrical & Morphological):** Independent feature set — feminine ending rate, terminal-punctuation enjambment proxy, line-length variance, contractions/elisions (`'tis`, `'t`, `i'th'`, `'ll`, `'st`), `-th/-s` verb endings (`hath/has`, `doth/does`), `ye/you`, `mine/my` before vowels, exclamations/oaths.
   - **Open-Set Guard:** Report Z-scored Cosine Delta distance to EVERY author centroid; flag any segment whose closest author still sits `> 2.5 σ` beyond that author's leave-one-play-out self-distance as `OPEN-SET OUTLIER (UNRESOLVED)`.
   - **Rule for claiming a co-author on any *Arden* segment:** Requires segment length `≥ L_min`, agreement between Lens A and Lens B, survival after Edward Allde compositor stripping, and `0 / 400+` permutation/null beats (`p < 0.0025`). Otherwise report honestly as `DISPUTED / UNDERPOWERED / UNRESOLVED`.
