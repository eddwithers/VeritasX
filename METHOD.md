# VeritasX Method — One Verification Engine Across Maths, Science & Archives

VeritasX began as a fork of [V3R1T4S](https://github.com/elder-plinius/V3R1T4S), an open-problem research kit built for conjectures, ciphers, and record tables. That kit taught a strict rule: **proof or it did not happen**. Over late 2026, we discovered the exact same verification engine works far outside pure mathematics — on 1592 printed plays, 1881 prison tattoo registers, 1941 art dealer stock books, ESA Gaia DR4 star catalogues, and 1 m airborne LiDAR.

Every noisy archive is often the same verification problem in disguise: **separating a faint, real signal from a louder background without fooling yourself.**

This document is for curious independent researchers, hobbyists, and small teams who want to contribute genuine, checkable groundwork without chasing hype or headlines. Most runs find nothing. A clean negative is a good day.

---

## Why One Engine Transfers Across Domains

AI models are fluent at pattern-matching and terrible at knowing when they are fooling themselves. The cure is not a bigger model — it is a mechanical contract that makes ungrounded claims fail before they ever leave your laptop.

| Domain | Noisy Background ("Haystack") | Real Signal Tested | VeritasX Release / Result |
|---|---|---|---|
| **Astronomy** (Gaia DR4) | Loose DR3 outer halo of known cluster UBC 1216 | 23 co-moving core stars anchored on LS I +63 141 | `Dano 1 / J0120.5+6323` ([DOI 10.5281/zenodo.25291091](https://doi.org/10.5281/zenodo.25291091)) |
| **Art Provenance** (Getty × NGA/Met) | 40,253 dealer stock rows with shifting titles & units | 1941 Legros bridge (`Δ = 0.24 cm`, verified in original ink) + 39 unlinked chains | `Knoedler × NGA & Met` ([DOI 10.5281/zenodo.25307899](https://doi.org/10.5281/zenodo.25307899)) |
| **Historical Biometrics** (MEPO 6) | 135,996 prison register rows with shared tattoo phrases | Custody overlaps disproving naive aliases + 2 reciprocal networks | `MEPO 6 Tattoo Networks` ([DOI 10.5281/zenodo.25307903](https://doi.org/10.5281/zenodo.25307903)) |
| **Early-Modern Literature** (EEBO-TCP) | Compositor spelling, canon-size asymmetry, closed-set bias | True accuracy ceiling, open-set failure, Scene 8 method bifurcation (no attribution claimed) | `Arden of Faversham Audit` ([DOI 10.5281/zenodo.25400540](https://doi.org/10.5281/zenodo.25400540)) |
| **Geospatial / LiDAR** (DEFRA 1 m DTM) | Urban edges, forestry tracks, stream gullies, known monuments | Strict woodland-masked enclosure screen | Blean Woods, Kent (honest clean negative — held local) |
| **Pure Mathematics** (SAT / DRAT) | Combinatorial search spaces | Machine-checked upper bounds & finite non-existence proofs | Open non-draft PRs on upstream `V3R1T4S` (`a(8) <= 87` `#1506`, `K8` windmill `#1277`, awaiting review); local bounds on `OEIS A399138` & Riesel base 891 |

Different datasets. Different file formats. **One verification contract.**

---

## The Five-Stage Cross-Domain Contract

Before publishing any finding — positive, negative, or methodological — every VeritasX investigation clears five gates:

1. **Freeze Before You Measure (`PREREG.md`).**
   Write down your hypothesis, exact data source, inclusion/exclusion rules, metric, threshold, and null design *before* looking at the target slice. If calibration exposes a bug in your design, record the deviation explicitly instead of silently shifting goalposts.

2. **Recover a Known Positive Control First.**
   Prove your pipeline finds something already established before trusting it on the unknown:
   - *Astronomy:* recover known open clusters inside your search cone.
   - *Art provenance:* verify known dealer-to-museum sales match within dimensional tolerance.
   - *Stylometry:* separate Act 1 of *Titus Andronicus* (Peele) from Acts 2–5 (Shakespeare).
   - *LiDAR:* recover Bigbury Camp / Homestall Wood Earthwork 2 before blind scanning.
   - *Maths:* verify your encoder reproduces known small SAT and UNSAT cases.

3. **Try Hard to Break It (Nulls & Open-Set Decoys).**
   Run the identical pipeline on at least 400 shuffled, shifted, or randomized controls — and, for classifiers or matchers, test **out-of-set decoys** that should not match at all. A matcher that assigns Thomas Lodge or *Locrine* to "Shakespeare vs Kyd" with 100% confidence is measuring forced choice, not truth.

4. **Check the Primary Source (Never Trust a Summary Alone).**
   Inspect the original FITS cutout, raw TEI-XML tag, 3,000 px IIIF handwritten ledger scan, original spreadsheet column, or formal `DRAT`/`LRAT` proof certificate.
   Real catches from our own automated adversarial AI and visual gates (note: numeric AI gate scores are internal bug-catching gates, never human peer review):
   - *Arden v1 (automated AI gate `BLOCK 5.5/10`):* caught our speaker-name stripper silently deleting `the` and `and` from the vocabulary — and a mismatched open-set threshold that made control rejection look `0.00` across the board. Both were fixed before `v2` cleared `SHIP 8.7/10` (automated AI gate).
   - *MEPO 6:* custody dates revealed two "matching" criminals were locked inside different prisons at the same time — killing a plausible false-positive alias.
   - *Blean Woods LiDAR:* visual inspection of the 1 m hillshade cutouts in the `36 km²` core atlas box caught an OpenStreetMap mask leak putting Canterbury roundabouts and housing estates inside the "woodland" scan. Once masked strictly to woodland (and extended across the `100 km²` pilot / `26.65 km²` strict eroded woodland interior), zero unrecorded rectilinear earthworks survived — a clean negative.

5. **Publish the Limits Alongside the Result.**
   Every release states plainly **"What this cannot prove"**:
   - LiDAR cannot date an earthwork.
   - A stock-book link does not prove wrongdoing or concealed ownership.
   - Closed-set stylometry on a 1592 Edward Allde print-shop text cannot prove sole authorship.
   - A solver timeout is `UNKNOWN`, never impossibility.
   - AI review is **not** human peer review.

---

## Start Your Own Investigation in One Weekend

Use the zero-dependency starter kit in [`templates/cross-domain-release/`](templates/cross-domain-release/):

1. Copy `PREREG_TEMPLATE.md` into a new local folder and freeze your hypothesis, positive control, null control, and epistemic boundary before fetching your target slice.
2. Stick strictly to open, legally reusable primary data (respect `robots.txt`, rate limits, CC0/CC BY/OGL terms, and never investigate or publish private details of living people).
3. Write a small, deterministic, offline verifier (`run_checks.sh` or `verify.py`) that reproduces every headline number from the bundled or hash-pinned inputs.
4. Run a fresh, independent adversarial audit against your finished package (a different model context, or a human specialist) and log every defect it catches in `REMEDIATION_MAP.md`.
5. Generate `SHA256SUMS`, run `python3 templates/cross-domain-release/check_release.py <your-release-dir> --clean-copy`, and archive to Zenodo or a public GitHub release only once every check prints `PASS` and you have approved the exact files.

---

## Who This Is For

You do not need a university cluster, a lab grant, or a viral thread to do honest scientific groundwork. Most open archives — ESA Gaia, Getty Provenance Index, EEBO-TCP, Environment Agency EDM returns, Old Bailey Online, OEIS — are sitting in public waiting for someone patient enough to clean the columns, run the controls, check the original ink, and publish the negative results alongside the positive ones.

Credit: Edd Withers ([ORCID 0009-0003-1069-2928](https://orcid.org/0009-0003-1069-2928)), Independent Researcher, United Kingdom, with AI research assistance (Theon / VeritasX). Built on the mechanical evidence tradition of [V3R1T4S](https://github.com/elder-plinius/V3R1T4S).
