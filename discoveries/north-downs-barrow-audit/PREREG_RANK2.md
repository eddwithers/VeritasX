Preregistration: Rank 2 — The False-Crest Signature Across Southern English Long & Oval Barrows

1. Hypothesis & Question

Historic England's listing for Julliberrie's Grave (1013000) states that the barrow sits on a "false crest" overlooking the Great Stour valley — positioned below the true ridge summit so it forms a local vertical horizon maximum from valley-floor viewpoints while remaining topographically shielded from the plateau behind. We test whether Early/Middle Neolithic scheduled long and oval barrows across Kent, Sussex, and southern England (n <= 40 triage cohort) exhibit statistically higher Skyline Silhouette Index (SSI) and Directional Horizon Asymmetry (DHA) than contour-matched topographic decoys.

2. Open Data Sources (OGL v3)

- Monument coordinates: planning.data.gov.uk/entity.json?dataset=scheduled-monument (filtered to long barrow / oval barrow names, anchored by positive controls 1013000 Julliberrie's Grave, 1013071 Jacket's Field, 1012523 Shrub's Wood, and 1005109 Coldrum).
- Elevation: DEFRA / Environment Agency National LiDAR Programme 2 m Composite DTM WCS (09ea3b37-df3a-4e8b-ac69-fb0842227b04__Lidar_Composite_Elevation_DTM_2m), 3 km x 3 km (1500 x 1500 pixels at 2 m) extracted in memory around each monument.

3. Metrics, Positive Controls & Null Model

- Positive Controls: 1013000 (Julliberrie's Grave), 1005109 (Coldrum), and Sussex downland false-crest candidates.
- Observer Set: Lower-elevation points within 150 m <= r <= 1400 m of a candidate site (z_obs < z_target - 5.0 m), evaluated along 36 azimuth rays (10 deg increments) and radial steps (20 m resolution).
- Skyline Silhouette Index (SSI): Fraction of lower-elevation observer samples along the 36 rays for which the line-of-sight elevation angle to the target cell (+1.8 m nominal mound/observer datum) is unobstructed and exceeds the maximum elevation angle of background terrain up to 400 m directly behind the target along the same ray (i.e. target breaks the local skyline from below).
- Directional Horizon Asymmetry (DHA): Ratio of maximum 180-degree hemisphere SSI to opposite 180-degree hemisphere SSI ((SSI_front - SSI_back) / (SSI_front + SSI_back + 1e-6)).
- Null Model: 400 contour-matched decoys per barrow drawn uniformly at random within 150 m <= r <= 1100 m of the monument inside the +-10 m elevation band of z_barrow (excluding r < 60 m barrow core). Empirical percentile rank p_rank = mean(SSI_barrow >= SSI_decoys) is computed per site, plus a cohort-wide Wilcoxon/binomial test on SSI_percentile > 0.50 and > 0.90.

4. Kill Conditions

- KILL_COVERAGE: < 10 monuments return valid (>70% non-NaN) 2 m EA DTM tiles.
- KILL_NULL: Cohort median decoy percentile lies between 0.40 and 0.60 and Julliberrie's Grave (1013000) scores < 75th percentile against its own 400 contour decoys (falsifying the specific false-crest distinction at 2 m bare-earth resolution).

5. What This Cannot Prove

- Bare-earth 2 m DTM represents modern terrain (including post-medieval quarries, road cuttings, and plough smoothing) and removes Neolithic woodland canopy, which may have masked viewsheds unless clearings existed.
- High skyline prominence demonstrates topographic consequence, not conscious ritual intent.
