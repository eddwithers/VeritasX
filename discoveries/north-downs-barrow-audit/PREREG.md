# Preregistration Index — North Downs Barrow Audit

This release combines two separately preregistered open-data audits around Julliberrie's Grave (`NHLE 1013000`, Chilham, Kent), plus one blocked probe documented for transparency:

- **`PREREG_RANK2.md`** — False-Crest Skyline Signature across Southern English Long & Oval Barrows (`35/36` monuments, `2 m` EA DTM LiDAR, `400` contour-matched decoys per site; extended post-triage with `16 m` mound-only stripping, `±1.5 m` TPI-matched spur controls, and `40 m` disc-flattening sensitivity audit).
- **`PREREG_RANK3.md`** — North Downs Ancient Woodland & Chalk-Pit Survival Filter (`58` corridor scheduled barrows from the national `scheduled-monument.csv` bulk dataset, `3,598` Natural England AWI polygons inside the corridor, `1,000` Monte Carlo draws, plus `2 × 2 km` 1 m LiDAR closed-pit checks).
- **Rank 1 (PAS Roman Hoard Magnet):** Terminated cleanly at endpoint-probe stage (`finds.org.uk` CSV/JSON returned Cloudflare HTTP `403` HTML challenge; zero scraping workarounds, zero PAS records stored).

## Controls & Epistemic Boundary
- **Positive controls:** Known false-crest/ridge comparators (`Julliberrie's Grave 1013000`, `Jacket's Field 1013071`, `Shrub's Wood 1012523`; **note:** `PREREG_RANK2.md` originally cited `1005109` for Coldrum in error — live `scheduled-monument.csv` showed `1005109` is *Skerton Bridge*, Lancaster, skipped cleanly, and actual Coldrum Megalithic Tomb is **`1013069`**, noted for v1.1 expansion) in Rank 2; woodland-preserved Stour/Medway monuments (`Jacket's Field`, `Shrub's Wood`, `Iffin Wood` barrows) in Rank 3.
- **Null controls:** `400` contour-matched and `±1.5 m` TPI-matched decoys per barrow in Rank 2; `1,000` elevation-band Monte Carlo spatial draws inside `40–210 m` OD in Rank 3.
- **Epistemic boundary:** See individual `PREREG_RANK*.md` files and `README.md` ("What This Cannot Prove"). Automated checks and AI audits are never human peer review.
