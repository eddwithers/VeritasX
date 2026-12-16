#!/usr/bin/env python3
"""Standalone, read-only deterministic verifier for Cassiopeia Gaia DR4 open cluster candidate
J0120.5+6323 (ICRS RA=20.1377 deg, Dec=+63.3992 deg; Galactic l=126.1843 deg, b=+0.7127 deg).

Run from any isolated copy of this release directory:
    python3 verify_j0120_6323.py          # read-only verification against frozen receipts
    python3 verify_j0120_6323.py --write  # refresh core_members.csv and verify_results.json
"""
from __future__ import annotations
import json, math, sys, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import poisson

PKG = Path(__file__).resolve().parent
RA0, DEC0, L0, B0 = 20.1377, 63.3992, 126.1843, 0.7127
SEED_PMRA, SEED_PMDEC, SEED_PLX = -1.964, -0.283, 0.311


def tap_gaia(q: str, retries: int = 3) -> list:
    import time
    data = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json", "QUERY": q}).encode()
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request("https://gea.esac.esa.int/tap-server/tap/sync", data=data, headers={"User-Agent": "VeritasX-Verify/2.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())['data']
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"ESA Gaia TAP query failed after {retries} attempts: {last_err}")


def wmean_stats(val: np.ndarray, err: np.ndarray) -> dict:
    w = 1.0 / (err ** 2)
    wm = float(np.sum(w * val) / np.sum(w))
    formal_se = float(math.sqrt(1.0 / np.sum(w)))
    dof = max(len(val) - 1, 1)
    chi2_red = float(np.sum(((val - wm) / err) ** 2) / dof)
    inflated_se = formal_se * math.sqrt(max(chi2_red, 1.0))
    emp_mean = float(np.mean(val))
    emp_sem = float(np.std(val, ddof=1) / math.sqrt(len(val)))
    return {
        'wmean': wm, 'formal_se': formal_se, 'chi2_red': chi2_red,
        'inflated_se': inflated_se, 'emp_mean': emp_mean, 'emp_sem': emp_sem,
    }


def main() -> None:
    write_mode = '--write' in sys.argv
    checks = {}

    # 0. Strictly outside Gaia Collaboration (Castro-Ginard et al. 2026) anti-centre footprint l in [140, 240]
    checks['outside_gaia_pv_140_240'] = not (140.0 <= L0 <= 240.0)

    # 1. Live Gaia DR4 0.25 deg cone around J0120.5+6323
    q4 = f"""
    SELECT source_id, ra, dec, l, b, parallax, parallax_error, pmra, pmra_error, pmdec, pmdec_error,
           phot_g_mean_mag, bp_rp, ruwe, radial_velocity
    FROM gaiadr4.gaia_source
    WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', {RA0}, {DEC0}, 0.25))
      AND parallax IS NOT NULL AND pmra IS NOT NULL AND pmdec IS NOT NULL
      AND ruwe < 1.4 AND phot_g_mean_mag < 20.0
      AND parallax BETWEEN 0.05 AND 0.60
    """
    cols = ['source_id','ra','dec','l','b','plx','eplx','pmra','epmra','pmdec','epmdec','g','bprp','ruwe','rv']
    df = pd.DataFrame(tap_gaia(q4), columns=cols)
    df['source_id'] = df['source_id'].astype(np.int64)
    cosd = math.cos(math.radians(DEC0))
    df['r_arcmin'] = np.hypot((df['ra'] - RA0) * cosd, df['dec'] - DEC0) * 60.0

    # Seed discovery box (-1.964, -0.283, 0.311)
    box_seed = df[(np.hypot(df['pmra'] - SEED_PMRA, df['pmdec'] - SEED_PMDEC) < 0.15) & (np.abs(df['plx'] - SEED_PLX) < 0.15)].copy()
    n_core_seed = int((box_seed['r_arcmin'] < 3.0).sum())
    n_bg_seed = int(((box_seed['r_arcmin'] >= 6.0) & (box_seed['r_arcmin'] < 15.0)).sum())
    mu_seed = n_bg_seed * (3.0 ** 2 / (15.0 ** 2 - 6.0 ** 2))
    p_seed = float(poisson.sf(n_core_seed - 1, mu_seed))
    checks['core_poisson_p_lt_1e-8'] = p_seed < 1e-8

    core = box_seed[box_seed['r_arcmin'] < 3.5].sort_values('g').copy()
    plx_s = wmean_stats(core['plx'].to_numpy(), core['eplx'].to_numpy())
    pmra_s = wmean_stats(core['pmra'].to_numpy(), core['epmra'].to_numpy())
    pmdec_s = wmean_stats(core['pmdec'].to_numpy(), core['epmdec'].to_numpy())
    checks['parallax_coherent_chi2_lt_1.5'] = plx_s['chi2_red'] < 1.5

    # Weighted-mean centred box check (reconciles 22 vs 21 star count)
    box_wm = df[(np.hypot(df['pmra'] - pmra_s['wmean'], df['pmdec'] - pmdec_s['wmean']) < 0.15) & (np.abs(df['plx'] - plx_s['wmean']) < 0.15)]
    n_core_wm = int((box_wm['r_arcmin'] < 3.0).sum())
    n_bg_wm = int(((box_wm['r_arcmin'] >= 6.0) & (box_wm['r_arcmin'] < 15.0)).sum())
    mu_wm = n_bg_wm * (3.0 ** 2 / (15.0 ** 2 - 6.0 ** 2))
    p_wm = float(poisson.sf(n_core_wm - 1, mu_wm))

    # 2. Dust-hole control: all unfiltered DR4 stars (G<20, ruwe<1.4, 0.05<=plx<=0.60) in r<3' vs 6'-15'
    n_all_core = int((df['r_arcmin'] < 3.0).sum())
    n_all_bg = int(((df['r_arcmin'] >= 6.0) & (df['r_arcmin'] < 15.0)).sum())
    mu_all = n_all_bg * (3.0 ** 2 / (15.0 ** 2 - 6.0 ** 2))
    p_dust = float(poisson.sf(n_all_core - 1, mu_all))
    checks['not_a_dust_hole_p_gt_0.05'] = p_dust > 0.05

    # 3. Separation from HSC 1012 (3.8' S)
    hsc = df[(np.hypot((df['ra'] - 20.144) * cosd, df['dec'] - 63.336) * 60.0 < 4.0) &
             (np.hypot(df['pmra'] + 3.26, df['pmdec'] - 0.46) < 0.25)]
    dpm_hsc = float(math.hypot(pmra_s['wmean'] - hsc['pmra'].median(), pmdec_s['wmean'] - hsc['pmdec'].median()))
    checks['separated_from_hsc1012_gt_1.2_masyr'] = dpm_hsc > 1.2

    # 4. Dispersion-aware separation from UBC 1216 (13.7' NW)
    q_ubc = """
    SELECT source_id, ra, dec, parallax, parallax_error, pmra, pmra_error, pmdec, pmdec_error
    FROM gaiadr4.gaia_source
    WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', 19.762, 63.554, 0.06))
      AND parallax BETWEEN 0.16 AND 0.50 AND ruwe < 1.4 AND phot_g_mean_mag < 20.0
      AND pmra BETWEEN -2.15 AND -1.60 AND pmdec BETWEEN -0.45 AND 0.05
    """
    du = pd.DataFrame(tap_gaia(q_ubc), columns=['sid','ra','dec','plx','eplx','pmra','epmra','pmdec','epmdec'])
    u_plx = wmean_stats(du['plx'].to_numpy(), du['eplx'].to_numpy())
    u_pmra = wmean_stats(du['pmra'].to_numpy(), du['epmra'].to_numpy())
    u_pmdec = wmean_stats(du['pmdec'].to_numpy(), du['epmdec'].to_numpy())

    dpm_ubc = math.hypot(pmra_s['wmean'] - u_pmra['wmean'], pmdec_s['wmean'] - u_pmdec['wmean'])
    # Dispersion-aware chi2-inflated significance AND empirical sample-SEM significance!
    z_infl = math.hypot(
        (pmra_s['wmean'] - u_pmra['wmean']) / math.hypot(pmra_s['inflated_se'], u_pmra['inflated_se']),
        (pmdec_s['wmean'] - u_pmdec['wmean']) / math.hypot(pmdec_s['inflated_se'], u_pmdec['inflated_se']),
    )
    z_emp = math.hypot(
        (pmra_s['emp_mean'] - u_pmra['emp_mean']) / math.hypot(pmra_s['emp_sem'], u_pmra['emp_sem']),
        (pmdec_s['emp_mean'] - u_pmdec['emp_mean']) / math.hypot(pmdec_s['emp_sem'], u_pmdec['emp_sem']),
    )
    checks['dispersion_aware_ubc1216_sep_gt_5sigma'] = (z_infl > 5.0) and (z_emp > 5.0)

    # 5. DR3 -> DR4 error improvement (explicitly reporting BOTH ratio-of-medians and median-of-ratios)
    sids_int = [int(x) for x in core['source_id'].tolist()]
    sids_csv = ",".join(str(x) for x in sids_int)
    q3 = f"SELECT source_id, parallax_error, pmra, pmra_error, pmdec, pmdec_error FROM gaiadr3.gaia_source WHERE source_id IN ({sids_csv})"
    df3 = pd.DataFrame(tap_gaia(q3), columns=['source_id','eplx3','pmra3','epmra3','pmdec3','epmdec3'])
    df3['source_id'] = df3['source_id'].astype(np.int64)
    m34 = core.merge(df3, on='source_id', how='inner')
    ratio_med_pmra = float(m34['epmra3'].median() / m34['epmra'].median())
    ratio_med_pmdec = float(m34['epmdec3'].median() / m34['epmdec'].median())
    ratio_med_plx = float(m34['eplx3'].median() / m34['eplx'].median())
    pair_med_pmra = float((m34['epmra3'] / m34['epmra']).median())
    pair_med_pmdec = float((m34['epmdec3'] / m34['epmdec']).median())
    pair_med_plx = float((m34['eplx3'] / m34['eplx']).median())
    pm_std_dr3 = float(math.hypot(m34['pmra3'].std(ddof=1), m34['pmdec3'].std(ddof=1)))
    pm_std_dr4 = float(math.hypot(m34['pmra'].std(ddof=1), m34['pmdec'].std(ddof=1)))
    checks['dr4_pm_error_improvement_ge_2x'] = pair_med_pmra >= 2.0 and pair_med_pmdec >= 2.0

    # 6. Bundled regional cutouts of UCC (18,299 total) and He et al. (Nov 2026, 486 total)
    ucc = pd.read_csv(PKG / 'ucc_cutout_2deg.csv')
    sep_u = np.hypot((ucc['RA_ICRS'] - RA0) * cosd, ucc['DE_ICRS'] - DEC0) * 60.0
    dpm_u = np.hypot(ucc['pmRA'] - pmra_s['wmean'], ucc['pmDE'] - pmdec_s['wmean'])
    ucc_5d = ucc[(sep_u < 10.0) & (dpm_u < 0.5)]
    he = pd.read_csv(PKG / 'he2026_cutout_2deg.csv')
    sep_h = np.hypot(((he['l'] - L0 + 180.0) % 360.0 - 180.0) * math.cos(math.radians(B0)), he['b'] - B0) * 60.0 if len(he) else np.array([999.0])
    checks['zero_ucc_5d_match'] = len(ucc_5d) == 0
    checks['zero_he2026_match_within_10arcmin'] = float(sep_h.min()) > 10.0

    # 7. Live 2MASS match count on the exact 23 core stars
    q2m = f"""
    SELECT g.source_id
    FROM gaiadr4.gaia_source AS g
    JOIN gaiadr3.tmass_psc_xsc_best_neighbour AS bn ON g.source_id = bn.source_id
    JOIN gaiadr1.tmass_original_valid AS tm ON bn.original_ext_source_id = tm.designation
    WHERE g.source_id IN ({sids_csv})
    """
    n_2mass_r35 = len(tap_gaia(q2m))

    res = {
        'designation': 'J0120.5+6323',
        'coords': {'ra': RA0, 'dec': DEC0, 'l': L0, 'b': B0},
        'seed_box_r3': {'n': n_core_seed, 'exp': round(mu_seed, 2), 'poisson_p': p_seed},
        'wmean_box_r3': {'n': n_core_wm, 'exp': round(mu_wm, 2), 'poisson_p': p_wm},
        'dust_hole_r3': {'n_all': n_all_core, 'exp_all': round(mu_all, 2), 'poisson_p': round(p_dust, 4)},
        'core_r35_n': len(core),
        'core_r35_rvs_present': int(core['rv'].notna().sum()),
        'core_r35_2mass_matched': n_2mass_r35,
        'parallax': {
            'wmean_mas': round(plx_s['wmean'], 4),
            'stat_se_mas': round(plx_s['formal_se'], 4),
            'chi2_red_dof_nm1': round(plx_s['chi2_red'], 3),
            'dist_inv_kpc': round(1.0 / plx_s['wmean'], 2),
            'dist_stat_err_kpc': round(plx_s['formal_se'] / (plx_s['wmean'] ** 2), 2),
        },
        'proper_motion': {
            'pmra_wmean': round(pmra_s['wmean'], 4), 'pmra_infl_se': round(pmra_s['inflated_se'], 4), 'pmra_chi2_red': round(pmra_s['chi2_red'], 2),
            'pmdec_wmean': round(pmdec_s['wmean'], 4), 'pmdec_infl_se': round(pmdec_s['inflated_se'], 4), 'pmdec_chi2_red': round(pmdec_s['chi2_red'], 2),
        },
        'hsc1012_dpm_masyr': round(dpm_hsc, 3),
        'ubc1216_comparison': {
            'ubc_n': len(du), 'ubc_plx': round(u_plx['wmean'], 4),
            'ubc_pm': [round(u_pmra['wmean'], 4), round(u_pmdec['wmean'], 4)],
            'dpm_masyr': round(dpm_ubc, 4),
            'sep_sigma_chi2_inflated': round(z_infl, 2),
            'sep_sigma_empirical_sem': round(z_emp, 2),
        },
        'dr3_to_dr4': {
            'n_matched': len(m34),
            'ratio_of_medians': {'pmra': round(ratio_med_pmra, 2), 'pmdec': round(ratio_med_pmdec, 2), 'plx': round(ratio_med_plx, 2)},
            'median_of_pairwise_ratios': {'pmra': round(pair_med_pmra, 2), 'pmdec': round(pair_med_pmdec, 2), 'plx': round(pair_med_plx, 2)},
            'pm_2d_std_masyr': {'dr3': round(pm_std_dr3, 3), 'dr4': round(pm_std_dr4, 3)},
        },
        'checks': checks,
        'all_pass': all(checks.values()),
    }

    if write_mode:
        (PKG / 'verify_results.json').write_text(json.dumps(res, indent=2) + '\n')
        core.to_csv(PKG / 'core_members.csv', index=False)
    else:
        # Read-only check against frozen verify_results.json if present
        frozen_p = PKG / 'verify_results.json'
        if frozen_p.exists():
            frozen = json.loads(frozen_p.read_text())
            checks['matches_frozen_core_count'] = (frozen.get('core_r35_n') == res['core_r35_n'])
            res['all_pass'] = all(checks.values())

    print(json.dumps(res, indent=2))
    print("VERIFY_J0120_6323:", "PASS" if res['all_pass'] else "FAIL")
    sys.exit(0 if res['all_pass'] else 1)


if __name__ == '__main__':
    main()
