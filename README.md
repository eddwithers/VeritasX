# VeritasX

**Independent open-data research across astronomy, art provenance, historical record-linking, early-modern stylometry and mathematics — one verification engine built for quiet groundwork, not hype.**

VeritasX is an independent research programme run by **Edd Withers** ([ORCID: 0009-0003-1069-2928](https://orcid.org/0009-0003-1069-2928)) with AI research assistance from Theon. It forked from a maths open-problem kit ([V3R1T4S](https://github.com/elder-plinius/V3R1T4S)) and turned the same mechanical evidence contract — pre-registration, positive controls, 400+ null/decoy tests, primary-source verification and adversarial pre-release audits — onto archival mysteries, museum records, early printed texts and astronomy on consumer hardware. It is built for people who want to contribute real, checkable groundwork rather than chase glory.

Read **[`METHOD.md`](METHOD.md)** for how one engine transfers across disciplines, or copy **[`templates/cross-domain-release/`](templates/cross-domain-release/)** to start your own reproducible open-data investigation.

- **Astronomy (Gaia DR4):** Deblending compact open-cluster candidates and verifying astrometric/photometric distinctiveness against public catalogues.
- **Art Provenance:** Deterministic cross-archive linking of historic dealer ledgers (Getty Knoedler & Goupil Stock Books) against open museum catalogues (National Gallery of Art, Metropolitan Museum of Art), backed by direct visual verification of original archival ink scans.
- **Historical Record-Linking:** Calibrated biometric/archival audits of nineteenth- and early-twentieth-century prison registers (The Digital Panopticon / Scotland Yard MEPO 6), enforcing custody-overlap and raw-register kill-checks to separate genuine historical networks from automated false positives.
- **Early-Modern Literary Stylometry:** Compositor-deconfounded, equal-play-calibrated authorship audits on public-domain EEBO-TCP TEI-XML plays, testing open-set non-candidate rejection and exact finite-population enumeration rather than overclaiming closed-set attributions.
- **Mathematics (Foundational Core):** Bounded nightly hunts, exact computations, proof-checked exclusions and honest dead-angle dossiers on open combinatorial and number-theoretic problems.

## Published Discoveries & Open-Data Releases

Every VeritasX release ships with a standalone read-only verifier, byte-deterministic vector figure generator, SHA-256 manifest, explicit negative controls and an independent adversarial pre-release audit:

| Release | Domain | Headline Verified Result | Zenodo DOI | Repo Path |
|---|---|---|---|---|
| **Dano 1 / `J0120.5+6323`** | Astronomy (Gaia DR4) | Compact, OB-anchored open-cluster candidate deblended from the halo of UBC 1216 in Cassiopeia | [10.5281/zenodo.25291091](https://doi.org/10.5281/zenodo.25291091) | [`discoveries/dano1-j0120.5+6323`](discoveries/dano1-j0120.5+6323) |
| **Getty Knoedler × NGA & Met Provenance Linkages (`v1.0.1`)** | Art Provenance | Primary-ink-verified missing provenance bridge for Alphonse Legros, *Hampstead Heath* (`NGA 1963.1.1` ← Knoedler `K-29203` / `#A2434`, 21 Nov 1941, `Δ = 0.24 cm`) + 39 unlinked Getty museum linkages (`median Δ = 0.34 cm`) + 4 negative controls | [10.5281/zenodo.25307899](https://doi.org/10.5281/zenodo.25307899) | [`discoveries/knoedler-provenance-nga-met`](discoveries/knoedler-provenance-nga-met) |
| **Scotland Yard MEPO 6 Reciprocal Tattoo Networks (`v2.0.0`)** | Historical Records | Gate G4 calibration (`74,309` tattooed exams), 4 failure modes of historical biometric matching, custody-overlap disproof (`388 / 376 / 364` d) and 2 custody-verified reciprocal prison tattoo networks in North London & Manchester (`135,996` MEPO 6 rows; `CC BY-NC 4.0` + `MIT`) | [10.5281/zenodo.25307903](https://doi.org/10.5281/zenodo.25307903) | [`discoveries/mepo6-victorian-tattoo-networks`](discoveries/mepo6-victorian-tattoo-networks) |
| ***Arden of Faversham* (Q1, 1592) — Adversarial Stylometry Audit (`v2.0.0`)** | Literary Stylometry (EEBO-TCP) | No authorship attribution claimed; strict inside-fold LOPO ceiling (`88.0%` CD @ 2,000w), matched open-set failure (`0.000` on Lodge & *Locrine*), both controls passing (*Titus* Q1, *Solyman & Perseda*), and exact 55-pair Scene 8 bifurcation (`52/55` CD Kyd-Stage vs `14/55` Zeta / 74.5% Shk) + Scenes 10–13 convergence (`55/55` CD, `40/55` Zeta) across 38 CC0 XMLs (`8.7/10` Gemini Carbon `SHIP`) | [10.5281/zenodo.25400540](https://doi.org/10.5281/zenodo.25400540) | [`discoveries/arden-1592-stylometry-audit`](discoveries/arden-1592-stylometry-audit) |
| **CLIWOC 2.1 — Ocean Drift & The Collapse to Greenwich (`v1.0.0`)** | Historical Oceanography | Cumulative DR trap exposed (`r=+0.94`), two-way zero-regression drift midpoint (`N=15,287`; `z=+18.01σ` null, `0/500`), and Greenwich meridian jump (`4.9% → 78.9%` across `287,116` logbook rows; `9/10` Gemini Carbon delta re-gate `SHIP`) | [10.5281/zenodo.25617228](https://doi.org/10.5281/zenodo.25617228) | [`discoveries/cliwoc-drift-currents`](discoveries/cliwoc-drift-currents) |
| **North Downs Barrow Audit — False Crest & Woodland Filter (`v1.0.0`)** | Landscape Archaeology (LiDAR) | Raw false-crest claim collapsed after mound-stripping & TPI spur matching (`88.8% → 60.0% → 53.5%`, `p=0.7359`); `24/58` (`41.4%`) scheduled Kent barrows inside `13.3%` Ancient Woodland (`4.60×`, `p=0.0010`; `9/10` Gemini Carbon delta re-gate `SHIP`) | [10.5281/zenodo.25617234](https://doi.org/10.5281/zenodo.25617234) | [`discoveries/north-downs-barrow-audit`](discoveries/north-downs-barrow-audit) |

## Four execution lanes, one evidence standard

These execution lanes describe how compute and budget are allocated, not four levels of certainty. Faster execution never upgrades a claim by itself.

| Lane | Purpose | Methods and equipment | Entry and stopping rules |
|---|---|---|---|
| **Slow** | Build knowledge cheaply and consistently. | Bounded routine hunts; current-source checks; small exact experiments; known-case calibration; dossiers of failed approaches and reusable tools. Cheap models and spare local capacity. | Fixed run/model budget; machine guards; save evidence and carry only justified next steps. |
| **Fast** | Investigate a specific worthwhile lead. | Time-boxed sprints; independent implementations; primary-source checks; adversarial falsification; small scaling pilots. Usually local cores; approved pro-tier reviewers for authorised promising leads. | Exact question and success test first; preregister experiments; checkpoints, caps and honest failure states. |
| **Super-fast** | Complete a measured computational workload that benefits from more hardware. | Owned spare cores or explicitly approved rented CPU/GPU machines, chosen for the actual algorithm. Partitioned non-overlapping work, immutable input hashes and independently checkable outputs. | Benchmark first; approve a total spending/resource cap; stop at cap or completion; retire rentals and verify deletion. |
| **Ultra-fast** | Apply specifically authorised frontier reasoning to an appropriate high-value bottleneck. | Intensive critique, synthesis or the final pre-submission reputational audit of a confirmed claim; always combined with executable verification rather than treating a model verdict as proof. | Explicitly authorised per release; never an always-on autonomous spend lane. |

## Evidence and release principles

1. **Name the question and check prior art first.** Read original catalogues, ledgers and primary scans — never rely on search snippets alone.
2. **Freeze criteria and test negative controls.** Every statistical or archival matcher must report calibration controls and explicit false-positive rejections alongside positives.
3. **Executable verification over prose.** Every claim ships with a read-only deterministic verifier and SHA-256 manifest. A checker pass alone does not establish novelty; AI review is not human peer review.
4. **Honest negatives count.** Disproved leads, ambiguous scans and dead angles are published openly rather than buried.
5. **Owner approval on every outward release.** Nothing publishes or leaves the machine without explicit approval of the exact package; private workspace configuration and personal details stay strictly local.

## What this repository contains

- **`METHOD.md`** — Plain-English and technical guide to the five-stage verification contract across maths, astronomy, art provenance, historical records, early print and geospatial screening.
- **`templates/cross-domain-release/`** — Zero-dependency starter kit (`PREREG_TEMPLATE.md`, stdlib-only `check_release.py`, self-tests and 5-minute quickstart) for anyone running reproducible open-data investigations.
- **`discoveries/`** — VeritasX's own audited, standalone, Zenodo-archived research releases (`dano1-j0120.5+6323`, `knoedler-provenance-nga-met`, `mepo6-victorian-tattoo-networks`, `arden-1592-stylometry-audit`, `cliwoc-drift-currents`, `north-downs-barrow-audit`).
- **Inherited upstream kit & history** — Preserved Git history and upstream directories (`kit/`, `known-knowns/`, `known-unknowns/`, `bank/`, `TROPHY_CASE.md`) retained from the original fork; inherited upstream results are **not** a VeritasX trophy count. Local orchestration and private workspace tooling remain on-machine.

---

### Upstream lineage & licensing

*VeritasX began as a fork of [Veritas / V3R1T4S](https://github.com/elder-plinius/V3R1T4S) by Pliny, whose open-problem kit inspired its mechanical evidence gates, and has since evolved into an independent multi-domain research programme shipping its own releases via Zenodo and domain-appropriate channels. Retain upstream authors' credit and third-party acknowledgements. Repository code is governed by [AGPL-3.0](LICENSE) and documentation/data by CC BY 4.0 unless a specific release directory carries its own `LICENSE` file (e.g. `discoveries/mepo6-victorian-tattoo-networks/LICENSE`, dual-licensed `CC BY-NC 4.0` for derived Digital Panopticon extracts + `MIT` for original Python scripts, in compliance with upstream University of Sheffield ORDA terms). See [LICENSING.md](LICENSING.md) and [LICENSE-DATA](LICENSE-DATA).*
