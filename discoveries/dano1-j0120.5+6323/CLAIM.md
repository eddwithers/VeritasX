# CLAIM — Gaia DR4 Open Cluster Candidate `Dano 1` (`J0120.5+6323`, Cassiopeia)

- **Status:** `HIGH-CONFIDENCE OPEN CLUSTER CANDIDATE` (provisional designation `Dano 1` proposed alongside IAU truncated coordinates `J0120.5+6323`, named for the author's dog; deblended from the Gaia DR3 outer halo of `UBC 1216`; awaits spectroscopic RVs, formal PARSEC/MIST isochrone fit, and Jacobi tidal-radius check before confirmed bound-cluster designation)
- **Author:** Edd Withers (`ORCID: 0009-0003-1069-2928`, with AI research assistance acknowledged)
- **Coordinates (ICRS / Galactic):** $\alpha = 20.1377^\circ$, $\delta = +63.3992^\circ$ ($01^{\mathrm{h}}20^{\mathrm{m}}33.05^{\mathrm{s}}, +63^\circ 23' 57.1''$, IAU truncated `J0120.5+6323`); $\ell = 126.1843^\circ$, $b = +0.7127^\circ$ (strictly outside Gaia Collaboration, Castro-Ginard et al. 2026 anti-centre PV band $\ell \in [140^\circ, 240^\circ]$)

## Summary of Verified Quantitative Evidence (`verify_j0120_6323.py`)

| Metric | Value | Notes / Source |
|---|---|---|
| Core count (discovery box, $r < 3.0'$) | $N = 22$ vs $3.86$ expected ($p = 1.78 \times 10^{-10}$) | Seed box $(-1.964, -0.283)\ \mathrm{mas\ yr^{-1}}$, $\varpi = 0.311$, radius $0.15$ |
| Core count (weighted-mean box, $r < 3.0'$) | $N = 21$ vs $3.52$ expected ($p = 2.11 \times 10^{-10}$) | Centred on $(-1.9806, -0.2890)\ \mathrm{mas\ yr^{-1}}$, $\varpi = 0.3091$ |
| Shifted-centre null control | $0 / 3{,}000$ trials $\ge N_{\mathrm{core}}$ | Random centres inside $15'$ |
| Dust-hole control (all DR4 stars, $r < 3.0'$) | $160$ vs $169.76$ expected ($p = 0.783$) | `G<20, ruwe<1.4, 0.05<=plx<=0.60`; rules out extinction hole |
| Core sample (`core_members.csv`, $r < 3.5'$) | $N = 23$ stars ($G = 11.52$–$19.51$, $r_{\mathrm{med}} = 1.86'$) | `0/23` DR4 RVs; `21/23` matched in 2MASS (full HDBSCAN $r_{50} \approx 2.5'$) |
| Parallax & distance | $\varpi = 0.3091 \pm 0.0063\ \mathrm{mas}$, $\chi^2_{\mathrm{red}} = 0.600$ ($\mathrm{dof}=22$) | $1/\varpi = 3.24 \pm 0.07\ \mathrm{kpc}$ (stat); $\sim 3.0$–$3.2\ \mathrm{kpc}$ incl. zero-point systematic |
| Proper motion ($\chi^2$-inflated SE) | $(-1.9806 \pm 0.0114, -0.2890 \pm 0.0138)\ \mathrm{mas\ yr^{-1}}$ | $\chi^2_{\mathrm{red}} = 16.35, 17.60$ (reflects internal velocity dispersion) |
| Separation from `HSC 1012` ($3.8'$ S) | $\Delta\mu = 1.475\ \mathrm{mas\ yr^{-1}}$ | Kinematically unrelated |
| Separation from `UBC 1216` ($13.7'$ NW, $N=46$) | $\Delta\mu = 0.1584\ \mathrm{mas\ yr^{-1}}$ ($\approx 2.4\ \mathrm{km\ s^{-1}}$) | **$7.44\sigma$** empirical SEM / **$10.04\sigma$** $\chi^2$-inflated |
| DR3 $\rightarrow$ DR4 astrometric improvement | Ratio of medians: $2.79\times, 3.15\times, 1.48\times$ | Median pairwise ratios: $2.64\times, 3.05\times, 1.44\times$; 2D PM std $0.233 \rightarrow 0.088\ \mathrm{mas\ yr^{-1}}$ |
| OB anchor star (`LS I +63 141`, $r = 0.59'$) | `Gaia DR4 511157428138883072` ($G = 11.52$, $G_{\mathrm{BP}}-G_{\mathrm{RP}} = 1.39$) | `ap_hot`/`ap_xp`: $T_{\mathrm{eff}} \approx 19.4$–$19.7\ \mathrm{kK}$, $A_G = 3.29$, $A_V = 3.70$, `age_flame` $= 21.7\ \mathrm{Myr}$ |
| Prior catalogue overlap (disclosed) | Zero centroid within $10'$ (UCC 18,299; He 2026 486; SIMBAD; VizieR) | **9/23 core stars** were assigned to `UBC_1216`'s $29.3'$ DR3 outer halo in Hunt & Reffert (2024); 1 star in Castro-Ginard et al. (2022) |

## Reproducibility

Every file in this release directory is self-contained and verified by `SHA256SUMS` (requires Python 3.9+ with `pip install numpy pandas scipy`):
- Run `python3 verify_j0120_6323.py` (read-only by default; queries ESA Gaia DR4/DR3 TAP live and compares against bundled `ucc_cutout_2deg.csv`, `he2026_cutout_2deg.csv`, and frozen `verify_results.json`).
- Run `python3 make_fig1_svg.py` to regenerate `FIG1_j0120_6323.svg` directly from live ESA Gaia TAP data.
- Run `shasum -a 256 -c SHA256SUMS` to verify package integrity.
