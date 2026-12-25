Preregistration: Rank 3 — Quarried, Ploughed, or Never Built? The North Downs Survival Filter

1. Hypothesis & Question

Two of the three Stour long/oval barrows (1013071 Jacket's Field and 1012523 Shrub's Wood) survived unnoticed until 1969–1970 inside dense upland woodland, while Julliberrie's Grave (1013000) sits on an unploughed downland spur clipped by a chalk quarry. We test two linked quantitative survival-bias predictions across Kent:

1. Ancient Woodland Survival Filter: Do scheduled prehistoric barrows in Kent occur at drastically higher spatial density inside Natural England Ancient Woodland Inventory (AWI) polygons than across elevation-matched (40–220 m OD North Downs band) non-wooded land?
2. Quarrying & Plough Taphonomy on 1 m LiDAR: Comparing two 2 km x 2 km (4 km^2) 1 m EA DTM tiles on the North Downs — the Chilham/Stour Valley corridor around Julliberrie's Grave vs an intensively farmed North Downs arable chalk plateau block — what is the local density of closed topographic depressions (chalk/marl pits and quarry hollows >= 0.6 m deep, 8–80 m wide)?

2. Open Data Sources (OGL v3)

- Scheduled Barrows: planning.data.gov.uk/entity.json?dataset=scheduled-monument filtered to Kent prehistoric barrows.
- Ancient Woodland Inventory (England): Natural England ArcGIS FeatureServer ([services.arcgis.com/JJzESW51TqeY9uat/arcgis/rest/services/Ancient_Woodland_England/FeatureServer/0/query](https://services.arcgis.com/JJzESW51TqeY9uat/arcgis/rest/services/Ancient_Woodland_England/FeatureServer/0/query), GeoJSON output clipped to Kent bbox).
- Elevation & 1 m Sink Morphology:
  - Coarse elevation-band background sampling across Kent/North Downs via bounded EA 2 m DTM micro-stamps (10 x 10 m) at stratified sample points (< 2 MB total) to determine exact AWI vs non-AWI land area fraction within the barrow elevation band (40–220 m OD), cross-checked against exact Shoelace polygon areas of Kent AWI rings.
  - Two 2 km x 2 km (2000 x 2000 float32 = ~16 MB each) EA 1 m DTM tiles for closed-depression (chalk/marl pit) detection using pure-numpy sliding-window local-minimum & rim-relief filtering.

3. Null Model & Positive Controls

- Positive Controls: 1013071 (Jacket's Field — expected inside/on edge of woodland), 1012523 (Shrub's Wood — expected inside woodland), 1013000 (Julliberrie's Grave — adjacent to historic chalk quarry scarp detectable on 1 m DTM).
- Null Model: 1,000 elevation-matched Monte Carlo point realisations across the Kent study window (55 km x 32 km Medway-to-Dover North Downs corridor, E: 560000..635000, N: 135000..168000) testing the null hypothesis that scheduled barrow survival is independent of Ancient Woodland cover (OR = 1.0).

4. Kill Conditions

- KILL_AWI_ENDPOINT: Natural England FeatureServer returns HTTP error / schema change preventing Kent AWI polygon retrieval.
- KILL_NO_FILTER: Odds ratio of barrow density inside AWI vs elevation-matched non-AWI is < 1.5 (p > 0.05), falsifying woodland as a primary preservation bottleneck for Kent scheduled mounds.

5. What This Cannot Prove

- NHLE Scheduled Monuments over-represent upstanding earthworks (more likely scheduled inside woods) relative to ploughed-out ring-ditch cropmarks known only from aerial photography in county HERs. An extreme odds ratio quantifies combined earthwork survival + scheduling visibility bias, bounding how strongly arable agriculture hides or flattens mounds outside woods.
