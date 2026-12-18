# *Arden of Faversham* (Q1, 1592) — Remediated Adversarial Stylometry Audit (v2 / Audit v5)

**Author:** Edd Withers (with AI research assistance; v1–v4 prototype via `z-ai/glm-5.3` and `gemini-4-neon`, v1 adversarial gate audit via `gemini-4-carbon` issuing `BLOCK 5.5/10`, v5 remediation implemented by `gemini-4-neon`, and v2 Reputational Gate re-audit cleared **`SHIP` (`8.7/10`, 8/8 privacy/security PASS)** by `gemini-4-carbon` on 2026-12-18; minor prose-only wording tidies applied post-audit without touching code, data, or figures).  
**Zenodo DOI:** [10.5281/zenodo.25400540](https://doi.org/10.5281/zenodo.25400540) (Concept DOI: [10.5281/zenodo.25400539](https://doi.org/10.5281/zenodo.25400539))  
**Target text:** *The Lamentable and True Tragedie of M. Arden of Feuersham in Kent* (Q1, 1592, STC 733, EEBO-TCP `A20951`, public-domain CC0 TEI-XML).  
**Claim boundary:** **No authorship attribution is claimed.** This package is a self-contained, deterministic methodological audit of closed-set pairwise stylometry on early-1590s English drama.

## Headline Findings (Verified in `arden_audit_v5_results.json`)

1. **Strict inside-fold LOPO accuracy ceiling (`L = 250..3,000` words):** With all English function words preserved (`top-10 MFW_200 = ['the', 'and', 'to', 'i', 'of', 'my', 'a', 'that', 'in', 'you']`), cleaned TEI parsing, and fold-internal MFW selection, equal-play LOPO accuracy for **Kyd-Stage vs Shakespeare** peaks at **88.0%** (Cosine Delta at `L = 2,000`; `85.5%` at `1,500`, `82.0%` at `3,000`) and **82.0%** (Craig's Zeta at `L = 3,000`). **Kyd-Stage vs Marlowe** caps at **71.0%** (Delta) / **67.5%** (Zeta) — remaining weakly powered at every length.
2. **Matched-estimator open-set rejection remains unreliable (`0.00–0.40` on 5 genuine 1590s non-candidate plays):** Calibrating `p95` strictly on the same estimator applied to controls (`mean_p95 = 0.9471`, `single_p95 = 0.9844` on Kyd-Stage vs Shakespeare at `L = 2,000`), *Fair Em* (`A21328`) and Robert Wilson's *Three Lords* (`A15517`) reach **40.0%** segment-mean rejection (`16.0%` / `13.8%` single-draw) and Munday/Chettle (`A07897`) reaches **10.0%**, whereas **Thomas Lodge (`A06184`) and *Locrine* (`A11262`) still suffer `0.000` segment-mean rejection** (with **100.0%** and **57.1%** confident false-claim rates, respectively). Closed-set pairwise numbers must therefore be interpreted strictly as relative leanings, never verified authorship.
3. **Both blind known-answer controls pass on both engines:**
   - ***Titus Andronicus* Q1 (`A12017`)** across all 330 exact 2-vs-2 Peele-vs-Shakespeare pairs: Act 1 (`3,700w`) → **Peele** (`0.988` CD / `0.754` Zeta); Acts 2–3 (`7,800w`) → **Shakespeare** (`0.145` / `0.158`); Acts 4–5 (`7,820w`) → **Shakespeare** (`0.164` / `0.106`).
   - ***Solyman & Perseda* (`A12578`)**: LOPO-6 whole play → **Kyd**; exact 11-pair Spanish-Tragedy-only test → **Kyd** on both Cosine Delta (`1.000`, `+0.5413`) and Craig's Zeta (`0.818`, `+11.36`).
4. **Exact 55-pair audit of *Arden of Faversham* (Q1 stage-direction-verified boundaries, `19,563` words):**
   - **Whole play (`19,563w`):** near-neutral (`31/55 = 0.564` CD, `27/55 = 0.491` Zeta).
   - **Scene 8 (`1,302w`, `sp 326–348`, Alice–Mosby quarrel):** engines sharply bifurcate — **Cosine Delta `52/55` (`0.946`, `+0.1853`) Kyd-Stage** (and Kyd leads size-normalised exclusive 3-grams 2:1, `1.83` vs `0.91`), against **Craig's Zeta `14/55` (`0.255`, `-8.06`, i.e. 74.5% Shakespeare)**.
   - **Scenes 10–13 (`2,970w`, `sp 398–533`):** unanimous **`55/55` (`1.000`, `+0.2284`) Cosine Delta** (unchanged across `Lref = 1,500`, `3,000`, and matched length) and **`40/55` (`0.727`, `+9.23`) Craig's Zeta** Kyd-Stage, plus Kyd leads exclusive 3-grams (`2.31` vs `1.38`). *(Caveat: both `Kyd-Stage` plays and `Arden` are 1592 Edward Allde quartos; residual unnormalised compositor signal aligns `Kyd-Stage` with `Arden`.)*
   - **Scenes 4–7 (`1,961w`) and Scene 14 (`3,503w`):** both engines lean Shakespeare/non-Kyd (`0.273 / 0.036` and `0.236 / 0.291`). Scene 9 (`1,268w`) splits in reverse (`0.127` CD vs `0.654` Zeta); Scenes 15–18 (`874w`) converge Kyd-ward (`54/55` CD / `48/55` Zeta) at underpowered length.
   - **Scene 10, lines 1–34 (`285w`, `sp 398–409`, Arden & Alice dawn speech):** far below reliable word-count floors; function-word and marker stylometry show zero lean toward Thomas Watson (`0.000` vs Kyd `N=1` exact and `0/55` vs Shakespeare, with lyric-vs-drama genre confounder), while exclusive 3-grams show a noisy small-sample spike (`n = 3` hits in `285w`: `('of','rest','it')` and `('rest','it','was')` — crossing the Alice→Arden speech boundary `sp 399→400` — plus `('time','nor','place')`, vs `11` Shakespeare, `4` Marlowe, `2` Kyd).

## Reproduction

```bash
python3 run_arden_v5_audit.py
shasum -a 256 -c SHA256SUMS
```

Requires Python 3.10+ and `numpy` only (fully offline; 38 public-domain CC0 EEBO-TCP Phase I XML texts bundled in `corpus/`).

## Files

- `run_arden_v5_audit.py` — deterministic v5 audit script (Gates G0–G4 + SVG figures)
- `tei_helpers.py` — cleaned TEI-XML extractor (no inline splits, NFKD/macron handling, Latin/note-stripped poem extractor)
- `AUDIT_SUMMARY_v5.md` — full technical report, boundary receipts, caveats, and PREREG deviations
- `REMEDIATION_MAP.md` — line-by-line mapping of every `gemini-4-carbon` v1 BLOCK finding to its v2/v5 fix
- `PREREG.md` — original frozen pre-registration prior to running *Arden*
- `arden_audit_v5_results.json` — machine-readable exact outputs for every gate (no self-referential hash)
- `FIG1_arden_calibration_and_split.svg`, `FIG2_arden_rolling_profile.svg` — publication SVGs
- `corpus_manifest.json`, `control_manifest.json`, `corpus/*.xml` — verified CC0 TEI-XML corpus (38 files)
- `SHA256SUMS` — external SHA-256 manifest covering every file in this release
