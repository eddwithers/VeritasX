# Gaia DR4 Deblends a Compact, OB-Anchored Open Cluster Candidate (`Dano 1` / `J0120.5+6323`) from the Halo of UBC 1216 in Cassiopeia

**Edd Withers**$^{1}$ ([ORCID: 0009-0003-1069-2928](https://orcid.org/0009-0003-1069-2928))  
$^{1}$Independent Researcher, United Kingdom  

**Target:** *Research Notes of the AAS* (RNAAS) + Zenodo open-data archive (`https://doi.org/10.5281/zenodo.25291091`)  
**Designation:** `Dano 1` (`J0120.5+6323`, IAU truncated J2000; 2026 December 16)  

---

## Abstract

I report the Gaia DR4 deblending of a compact, reddened, OB-anchored open cluster candidate in Cassiopeia, **`Dano 1` (`J0120.5+6323`)** ($\alpha=20.1377^\circ, \delta=+63.3992^\circ$; $\ell=126.1843^\circ, b=+0.7127^\circ$), outside the Gaia DR4 anti-centre footprint ($\ell\in[140^\circ,240^\circ]$). Although Hunt & Reffert (2024) placed 9 of the 23 core stars in the $29.3'$ DR3 halo of `UBC 1216` ($13.7'$ NW), Gaia DR4's $2.6$–$3.2\times$ smaller proper-motion errors shrink the 2D scatter from $0.233$ to $0.088\ \mathrm{mas\ yr^{-1}}$, separating `Dano 1` by $\Delta\mu=0.158\ \mathrm{mas\ yr^{-1}}$ ($7.4$–$10.0\sigma$ dispersion-aware) around B star **LS I +63 141** ($G=11.52$, $r=0.59'$). Core counts give $N=22$ vs $3.86$ expected ($p=1.78\times10^{-10}$), $\varpi=0.3091\pm0.0063\ \mathrm{mas}$ ($d\approx3.0$–$3.2\ \mathrm{kpc}$), and no dust window ($p=0.783$). Lacking radial velocities or isochrone/boundness fits, `Dano 1` remains a strong cluster candidate.

---

## 1. Introduction & Archive Deblending

Gaia Data Release 4 (DR4) reduces proper-motion uncertainties for faint Galactic-plane stars by $2.6$–$3.2\times$ relative to DR3, resolving distant ($d > 2.5\ \mathrm{kpc}$) cluster pairs previously blurred in DR3 clustering runs. Because the Gaia Collaboration DR4 Performance Verification study (Gaia Collaboration, Castro-Ginard et al. 2026) targeted the Galactic anti-centre ($\ell \in [140^\circ, 240^\circ]$), I ran a 100-cone blind scan of `gaiadr4.gaia_source` outside that band (`ruwe < 1.4`, $G < 20$, $0.05 \le \varpi \le 0.60\ \mathrm{mas}$), recovering 71 catalogued clusters and isolating one compact unresolved core in Cassiopeia: **`Dano 1`** (provisional designation proposed alongside IAU truncated coordinates **`J0120.5+6323`** for $01^{\mathrm{h}}20^{\mathrm{m}}33.05^{\mathrm{s}}, +63^\circ 23' 57.1''$; named for the author's dog, pending SIMBAD/UCC indexing).

Crossmatching against the Unified Cluster Catalogue (Perren et al. 2023; 18,299 entries), the Gaia DR3 + 2MASS catalogue of He et al. (2026; 486 clusters), SIMBAD, and VizieR (Bica et al. 2019; Dias et al. 2021; Hao et al. 2022; Chi et al. 2023; He et al. 2023; Cavallo et al. 2024; Hunt & Reffert 2024) yields zero catalogued centroids within $10'$ matching `J0120.5+6323` in 5D astrometry; `HSC 1012` ($3.8'$ S) is kinematically unrelated ($\Delta\mu = 1.48\ \mathrm{mas\ yr^{-1}}$). However, the Hunt & Reffert (2024) member table (`J/A+A/686/A42/members`) already assigns **9 of the 23 core stars** (`Prob = 0.978–1.000`; 11 within $4'$) to the $29.3'$ DR3 outer halo ($N = 73$) of `UBC 1216` ($13.7'$ NW; Castro-Ginard et al. 2022, which included 1 star here, `511158458931031424`). Across these 23 stars, DR3 formal errors were $2.79\times$ ($\mu_{\alpha*}$), $3.15\times$ ($\mu_\delta$), and $1.48\times$ ($\varpi$) larger by ratio of medians ($2.64\times, 3.05\times, 1.44\times$ median pairwise ratios), inflating DR3 2D proper-motion scatter to $0.233\ \mathrm{mas\ yr^{-1}}$—wider than the $0.158\ \mathrm{mas\ yr^{-1}}$ offset from `UBC 1216` so DR3 HDBSCAN bridged the gap. DR4 shrinks this scatter to $0.088\ \mathrm{mas\ yr^{-1}}$, cleanly deblending the two cores (Figure 1).

---

## 2. Properties, Separation from UBC 1216 & Caveats

Inside the discovery box around $(-1.964, -0.283)\ \mathrm{mas\ yr^{-1}}$, $\varpi = 0.311\ \mathrm{mas}$ (radius $0.15$), $N = 22$ stars lie inside $r < 3.0'$ vs $3.86$ expected from the $6'$–$15'$ annulus ($p = 1.78 \times 10^{-10}$). Re-centring on the weighted mean $(-1.981, -0.289)\ \mathrm{mas\ yr^{-1}}$, $\varpi = 0.3091\ \mathrm{mas}$ gives $N = 21$ vs $3.52$ ($p = 2.11 \times 10^{-10}$); $0/3{,}000$ shifted centres within $15'$ match this count. Unfiltered DR4 counts inside $r < 3.0'$ ($160$ vs $169.8$, $p = 0.783$) rule out a dust window.

The 23 core stars inside $r < 3.5'$ ($G = 11.52$–$19.51$, median radius $r_{\mathrm{med}} = 1.86' \approx 1.7\ \mathrm{pc}$; untruncated HDBSCAN $r_{50} \approx 2.5'$; $21/23$ in 2MASS) share $\varpi = 0.3091 \pm 0.0063\ \mathrm{mas}$ ($\chi^2_{\mathrm{red}} = 0.600$, $\mathrm{dof} = 22$). Naive inversion gives $d = 3.24 \pm 0.07\ \mathrm{kpc}$ (statistical); allowing for Gaia parallax zero-point systematics ($\Delta\varpi_{\mathrm{ZP}} \sim -0.015$ to $-0.025\ \mathrm{mas}$; cf. Lindegren et al. 2021) gives $d \approx 3.0$–$3.2\ \mathrm{kpc}$ ($\pm 0.2\ \mathrm{kpc}$ systematic; `ap_xp` median `distance_gspphot` $= 2.71\ \mathrm{kpc}$). Weighted mean proper motion is $(\mu_{\alpha*}, \mu_\delta) = (-1.9806 \pm 0.0114, -0.2890 \pm 0.0138)\ \mathrm{mas\ yr^{-1}}$ ($\chi^2$-inflated for $\chi^2_{\mathrm{red}} = 16.4, 17.6$ reflecting internal dispersion $\sigma_v \approx 1.0\ \mathrm{km\ s^{-1}}$).

Against the 46 DR4 members of `UBC 1216` inside $r < 3.6'$ of $(19.762^\circ, +63.554^\circ)$—$\varpi = 0.3223\ \mathrm{mas}$, $(\mu_{\alpha*}, \mu_\delta) = (-1.8798, -0.1667)\ \mathrm{mas\ yr^{-1}}$—`J0120.5+6323` lies $13.7'$ ($\approx 12.5\ \mathrm{pc}$) SE across a density trough with $\Delta\mu = 0.1584\ \mathrm{mas\ yr^{-1}}$ ($\approx 2.4\ \mathrm{km\ s^{-1}}$), significant at **$7.44\sigma$** (empirical SEM) and **$10.04\sigma$** ($\chi^2$-inflated; naive formal errors neglect internal dispersion and exceed $34\sigma$).

The brightest core star ($r = 0.59'$) is **LS I +63 141** (Hardorp et al. 1959; `Gaia DR4 511157428138883072`, $G = 11.52$, $G_{\mathrm{BP}} - G_{\mathrm{RP}} = 1.39$). Gaia DR4 `ap_hot`/`ap_xp` confirm a hot, reddened B star ($T_{\mathrm{eff,esphs}} = 19{,}396 \pm 2{,}506\ \mathrm{K}$, $T_{\mathrm{eff,gspphot}} = 19{,}656\ \mathrm{K}$, $A_G = 3.29\ \mathrm{mag}$, $A_{V,\mathrm{esphs}} = 3.70 \pm 0.08\ \mathrm{mag}$, `age_flame` $= 21.7\ \mathrm{Myr}$), matching the reddened core sequence (median $A_G = 3.03\ \mathrm{mag}$, 23/23 stars). **Caveats:** $0/23$ stars have DR4 radial velocities, and no formal PARSEC/MIST isochrone or Jacobi tidal-radius boundness fit has been performed; I classify `J0120.5+6323` as a high-confidence open cluster candidate (plausibly a young companion to `UBC 1216`).

---

![Figure 1](FIG1_j0120_6323.svg)

**Figure 1.** Gaia DR4 summary for **`Dano 1` (`J0120.5+6323`)** ($N = 23$, $r < 3.5'$, $r_{\mathrm{med}} = 1.86'$, $\varpi = 0.3091 \pm 0.0063\ \mathrm{mas}$, $d \approx 3.0$–$3.2\ \mathrm{kpc}$, $(\mu_{\alpha*}, \mu_\delta) = (-1.981, -0.289)\ \mathrm{mas\ yr^{-1}}$). **(a)** Sky map vs `UBC 1216` ($N = 46$, orange; $13.7'$ NW; red star = `LS I +63 141`, $G = 11.52$). **(b)** DR4 VPD ($7.4$–$10.0\sigma$ dispersion-aware offset). **(c)** DR4 CMD over $6'$–$15'$ field (grey). **(d)** DR3 (open, 2D $\sigma = 0.233$) to DR4 (blue, $0.088\ \mathrm{mas\ yr^{-1}}$) PM collapse deblending `Dano 1` from `UBC 1216`.

---

## Acknowledgements & Data Availability

Uses ESA *Gaia* (DR3/DR4), SIMBAD, VizieR, 2MASS, and UCC. Automated scripting and adversarial checks used AI assistance (Hermes/VeritasX; Gemini 4 Neon, Gemini 4 Carbon, GPT-5.4-mini); all statistics and plots reproduce deterministically from ESA Gaia TAP via `verify_j0120_6323.py` with `core_members.csv` and receipts on Zenodo (`10.5281/zenodo.25291091`).

## References

- Bica, E., et al. 2019, AJ, 157, 12
- Castro-Ginard, A., et al. 2022, A&A, 661, A118
- Cavallo, L., et al. 2024, AJ, 167, 12
- Chi, H., et al. 2023, ApJS, 266, 36
- Dias, W. S., et al. 2021, MNRAS, 504, 356
- Gaia Collaboration, Castro-Ginard, A., et al. 2026, arXiv:2612.03738
- Hao, C. J., et al. 2022, A&A, 660, A4
- Hardorp, J., et al. 1959, Luminous Stars in the Northern Milky Way, I
- He, Z., et al. 2023, ApJS, 264, 8
- He, Z., Wang, X., Cui, Q., Luo, Y., & Wang, K. 2026, arXiv:2611.29181 (Zenodo 24431850)
- Hunt, E. L., & Reffert, S. 2024, A&A, 686, A42
- Lindegren, L., et al. 2021, A&A, 649, A4
- Perren, G. I., et al. 2023, MNRAS, 526, 4107 (UCC; Zenodo 20705026)
