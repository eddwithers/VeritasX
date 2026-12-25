#!/usr/bin/env python3
"""Analyze CLIWOC 2.1 dead-reckoning vs observed residuals (PREREG.md)."""
import csv, gzip, json, math, random
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import numpy as np

INP = Path(__file__).resolve().parent / "cliwoc_nav.tsv.gz"
OUT_JSON = Path(__file__).resolve().parent / "drift_analysis.json"
OUT_GRID = Path(__file__).resolve().parent / "drift_grid_4deg.json"

def parse_dms(deg_s, min_s, sec_s, hem_s, is_lat):
    if not deg_s or not hem_s:
        return None
    h = hem_s.strip().upper()
    valid = ("N", "S") if is_lat else ("E", "W")
    if h not in valid:
        return None
    try:
        d = float(deg_s)
        m = float(min_s) if min_s else 0.0
        s = float(sec_s) if sec_s else 0.0
    except ValueError:
        return None
    val = d + m / 60.0 + s / 3600.0
    if is_lat and val > 90.0:
        return None
    if not is_lat and val > 360.0:
        return None
    if h in ("S", "W"):
        val = -val
    return val

def wrap180(x):
    return (x + 180.0) % 360.0 - 180.0

def parse_float(s):
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None

def parse_int(s):
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None

def compass_to_deg(s):
    # CLIWOC D / CurrentDir often stored in degrees (0-360) or 32-point codes
    v = parse_float(s)
    if v is not None and 0 <= v <= 360:
        return v
    return None

def main():
    rng = random.Random(20261222)
    counts = Counter()
    by_nat = Counter()
    by_nat_both = Counter()
    by_era_both = Counter()
    by_lonind_both = Counter()
    by_latind_both = Counter()

    # Store compact tuples for paired rows (non-anchored, valid obs & dr)
    # tuple: (year, month, day, c1, ship, voy, zm, latind, lonind, lat, lon, drlat, drlon,
    #         glob_lat, glob_lon, dlat, dlon_east_deg, cur_dir, cur_spd, decl, wind_d, wind_f, cmg)
    rows_lat_pair = []   # any non-anchored with valid Lat & drLat
    rows_lon_pair = []   # any non-anchored with valid Lon & drLong
    rows_full_pair = []  # both lat & lon pairs valid

    voy_series = defaultdict(list)

    with gzip.open(INP, "rt", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter="\t")
        for row in r:
            counts["total"] += 1
            anc = row.get("Anchored", "").strip()
            if anc and anc != "0":
                counts["anchored_excluded"] += 1
                continue
            c1 = row.get("C1", "").strip() or "UNK"
            by_nat[c1] += 1

            yr = parse_int(row.get("Year") or row.get("YR"))
            mo = parse_int(row.get("Month") or row.get("MO"))
            dy = parse_int(row.get("Day") or row.get("DY"))

            olat = parse_dms(row["LatDeg"], row["LatMin"], row["LatSec"], row["LatHem"], True)
            olon = parse_dms(row["LongDeg"], row["LongMin"], row["LongSec"], row["LongHem"], False)
            dlat_raw = parse_dms(row["drLatDeg"], row["drLatMin"], row["drLatSec"], row["drLatHem"], True)
            dlon_raw = parse_dms(row["drLongDeg"], row["drLongMin"], row["drLongSec"], row["drLongHem"], False)
            glat = parse_float(row.get("latitude"))
            glon = parse_float(row.get("longitude"))

            if olat is not None and dlat_raw is not None:
                counts["lat_pair_raw"] += 1
            if olon is not None and dlon_raw is not None:
                counts["lon_pair_raw"] += 1
            if olat is not None and olon is not None and dlat_raw is not None and dlon_raw is not None:
                counts["both_pair_raw"] += 1
                by_nat_both[c1] += 1
                if yr:
                    era = "<1775" if yr < 1775 else ("1775-1790" if yr <= 1790 else ("1791-1820" if yr <= 1820 else ">1820"))
                    by_era_both[era] += 1
                lonind = row.get("LonInd", "").strip()
                latind = row.get("LatInd", "").strip()
                by_lonind_both[lonind] += 1
                by_latind_both[latind] += 1

                # Residual obs - dr (positive = ship ended up further EAST / NORTH than DR predicted)
                res_lat = olat - dlat_raw
                res_lon_raw = wrap180(olon - dlon_raw)
                cos_phi = math.cos(math.radians(glat if glat is not None else olat))
                res_lon_nm = res_lon_raw * 60.0 * max(cos_phi, 0.05)  # nautical miles east (+E)
                res_lat_nm = res_lat * 60.0                            # nautical miles north (+N)
                res_lon_deg_e = res_lon_raw * cos_phi                  # great-circle deg east

                cur_dir = compass_to_deg(row.get("CurrentDir", ""))
                cur_spd = parse_float(row.get("CurrentSpeed", ""))
                decl = parse_float(row.get("Decl", ""))
                wd = parse_float(row.get("D", ""))
                wf = parse_float(row.get("W", ""))
                cmg = parse_float(row.get("CMG", ""))
                zm = row.get("ZeroMeridian", "").strip().upper()
                pos_c = row.get("PosCoastal", "").strip()

                rec = (
                    yr, mo, dy, c1, zm, latind, lonind,
                    glat, glon, olat, olon, dlat_raw, dlon_raw,
                    res_lat, res_lon_raw, res_lon_deg_e, res_lat_nm, res_lon_nm,
                    cur_dir, cur_spd, decl, wd, wf, cmg, pos_c
                )
                rows_full_pair.append(rec)

                # Voyage sequence for H2 autocorrelation / cumulative-vs-daily test
                ship = row.get("ShipName", "").strip()
                voy = row.get("VoyageIni", "").strip()
                if ship and yr and mo and dy and glat is not None and glon is not None:
                    try:
                        ord_d = date(yr, mo, dy).toordinal()
                        voy_series[(c1, ship, voy, zm)].append((ord_d, res_lat_nm, res_lon_nm, olat, olon, dlat_raw, dlon_raw, lonind, latind))
                    except ValueError:
                        pass

    print("COUNTS:", dict(counts))
    print("BY_NAT_BOTH:", dict(by_nat_both.most_common(10)))
    print("BY_ERA_BOTH:", dict(sorted(by_era_both.items())))
    print("BY_LONIND_BOTH:", dict(by_lonind_both.most_common(10)))
    print("BY_LATIND_BOTH:", dict(by_latind_both.most_common(10)))

    # ── H2: Cumulative DR vs Daily-reset DR test ─────────────────────────
    # Compare day-to-day autocorrelation of res_lon_nm and whether |res_lon_nm| grows
    # linearly day-over-day vs flips/resets around zero!
    autocorr_by_nat = {}
    diff_stats_by_nat = {}
    for nat in ("NL", "UK", "ES", "FR"):
        x_t, x_t1, dx_abs, raw_abs = [], [], [], []
        n_consec = 0
        for (c1, ship, voy, zm), seq in voy_series.items():
            if c1 != nat or len(seq) < 3:
                continue
            seq.sort(key=lambda t: t[0])
            for i in range(1, len(seq)):
                d0, la0, lo0, ol0, on0, dl0, dn0, li0, ai0 = seq[i - 1]
                d1, la1, lo1, ol1, on1, dl1, dn1, li1, ai1 = seq[i]
                if d1 - d0 == 1 and abs(lo0) <= 300 and abs(lo1) <= 300:
                    x_t.append(lo0)
                    x_t1.append(lo1)
                    dx_abs.append(abs(lo1 - lo0))
                    raw_abs.append(abs(lo1))
                    n_consec += 1
        if n_consec >= 50:
            a, b = np.array(x_t), np.array(x_t1)
            corr = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0
            autocorr_by_nat[nat] = {
                "n_consec_days": n_consec,
                "lag1_autocorr_res_lon": round(corr, 4),
                "median_abs_raw_nm": round(float(np.median(raw_abs)), 2),
                "median_abs_step_nm": round(float(np.median(dx_abs)), 2),
                "interpretation": "cumulative_DR_likely" if corr > 0.6 else ("mixed" if corr > 0.2 else "daily_reset_DR_likely")
            }
    print("\nH2 AUTOCORRELATION (res_lon_nm, consecutive days, |res|<=300nm):")
    print(json.dumps(autocorr_by_nat, indent=2))

    # Also test cumulative vs daily step specifically for LonInd == 2 vs LonInd == 1 vs LonInd == 6
    autocorr_by_lonind = {}
    for li_target in ("1", "2", "3", "4", "5", "6"):
        x_t, x_t1, dx_abs, raw_abs = [], [], [], []
        for (c1, ship, voy, zm), seq in voy_series.items():
            if len(seq) < 3:
                continue
            seq.sort(key=lambda t: t[0])
            for i in range(1, len(seq)):
                d0, la0, lo0, ol0, on0, dl0, dn0, li0, ai0 = seq[i - 1]
                d1, la1, lo1, ol1, on1, dl1, dn1, li1, ai1 = seq[i]
                if d1 - d0 == 1 and li0 == li_target and li1 == li_target and abs(lo0) <= 600 and abs(lo1) <= 600:
                    x_t.append(lo0)
                    x_t1.append(lo1)
                    dx_abs.append(abs(lo1 - lo0))
                    raw_abs.append(abs(lo1))
        if len(x_t) >= 50:
            a, b = np.array(x_t), np.array(x_t1)
            corr = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0
            autocorr_by_lonind[li_target] = {
                "n": len(x_t),
                "lag1_autocorr": round(corr, 4),
                "median_abs_raw_nm": round(float(np.median(raw_abs)), 2),
                "median_abs_step_nm": round(float(np.median(dx_abs)), 2),
            }
    print("\nH2 BY LONIND:")
    print(json.dumps(autocorr_by_lonind, indent=2))

    # Print 3 concrete consecutive voyage examples to inspect sign & reset by eye!
    print("\nSAMPLE CONSECUTIVE SEQUENCES (NL, UK, ES):")
    shown = Counter()
    for (c1, ship, voy, zm), seq in voy_series.items():
        if c1 not in ("NL", "UK", "ES") or shown[c1] >= 1 or len(seq) < 12:
            continue
        seq.sort(key=lambda t: t[0])
        # find 6 consecutive days
        run = []
        for i in range(len(seq) - 6):
            if all(seq[i+k+1][0] - seq[i+k][0] == 1 for k in range(5)) and all(abs(seq[i+k][2]) < 300 for k in range(6)):
                run = seq[i:i+6]
                break
        if run:
            shown[c1] += 1
            print(f"  [{c1}] {ship} (voy={voy}, zm={zm}):")
            for t in run:
                print(f"    ord={t[0]} LonInd={t[7]} LatInd={t[8]}  obs=({t[3]:.2f},{t[4]:.2f})  dr=({t[5]:.2f},{t[6]:.2f})  obs-dr_nm=(N:{t[1]:+.1f}, E:{t[2]:+.1f})")

    # ── Ground-truth check vs explicit CurrentDir/CurrentSpeed rows ──────
    # Compare vector (obs - dr) against reported CurrentDir (note: oceanographic "to" vs "from")
    paired_cur = []
    for rec in rows_full_pair:
        (yr, mo, dy, c1, zm, latind, lonind, glat, glon, olat, olon, dlat_r, dlon_r,
         res_lat, res_lon_raw, res_lon_e, res_lat_nm, res_lon_nm,
         cur_dir, cur_spd, decl, wd, wf, cmg, pos_c) = rec
        if cur_dir is not None and abs(res_lat_nm) <= 150 and abs(res_lon_nm) <= 150 and (res_lat_nm**2 + res_lon_nm**2) > 1.0:
            # unit vector of obs - dr
            mag = math.hypot(res_lon_nm, res_lat_nm)
            ue, un = res_lon_nm / mag, res_lat_nm / mag
            # compass vector for CurrentDir (bearing CW from North)
            rad = math.radians(cur_dir)
            ce, cn = math.sin(rad), math.cos(rad)
            dot = ue * ce + un * cn  # +1 if CurrentDir matches obs - dr ("set towards")
            paired_cur.append(dot)
    cur_check = {}
    if paired_cur:
        arr = np.array(paired_cur)
        cur_check = {
            "n": int(len(arr)),
            "mean_cos_angle_obs_minus_dr_vs_CurrentDir": round(float(arr.mean()), 4),
            "median_cos_angle": round(float(np.median(arr)), 4),
            "frac_positive_alignment": round(float((arr > 0).mean()), 4),
        }
    print("\nEXPLICIT CurrentDir GROUND-TRUTH CHECK:")
    print(json.dumps(cur_check, indent=2))

    # ── Filter for clean single-day residual (PREREG rule: <=2.5 deg -> 150 nm) ──
    # Also compute a strict DAILY-RESET subset (|res_lat|<=2.0, |res_lon_e|<=2.0, valid glat/glon)
    # AND compute a SECOND dataset: consecutive-day DIFFERENCE d(obs - dr) (works even for cumulative DR!)
    clean_raw = []
    rejected_jump = 0
    rejected_noloc = 0
    for rec in rows_full_pair:
        (yr, mo, dy, c1, zm, latind, lonind, glat, glon, olat, olon, dlat_r, dlon_r,
         res_lat, res_lon_raw, res_lon_e, res_lat_nm, res_lon_nm,
         cur_dir, cur_spd, decl, wd, wf, cmg, pos_c) = rec
        if glat is None or glon is None:
            rejected_noloc += 1
            continue
        if abs(res_lat) > 2.5 or abs(res_lon_e) > 2.5:
            rejected_jump += 1
            continue
        clean_raw.append((glat, glon, res_lon_nm, res_lat_nm, yr, c1, lonind, decl))

    print(f"\nCLEAN RAW SINGLE-DAY ROWS: {len(clean_raw):,} (rejected jump>2.5deg: {rejected_jump:,}, no global lat/lon: {rejected_noloc:,})")

    # Build consecutive-day DELTA(obs - dr) series (cancels ANY constant meridian offset AND cumulative DR drift!)
    # Wait: if dr resets daily, delta = today_drift - yesterday_drift (noisy); if dr is cumulative, delta = today_drift!
    # So check BOTH clean_raw AND clean_delta!
    clean_delta = []
    for (c1, ship, voy, zm), seq in voy_series.items():
        if len(seq) < 2:
            continue
        seq.sort(key=lambda t: t[0])
        for i in range(1, len(seq)):
            d0, la0, lo0, ol0, on0, dl0, dn0, li0, ai0 = seq[i - 1]
            d1, la1, lo1, ol1, on1, dl1, dn1, li1, ai1 = seq[i]
            if d1 - d0 != 1:
                continue
            dla = la1 - la0
            dlo = lo1 - lo0
            if abs(dla) <= 150 and abs(dlo) <= 150:
                clean_delta.append((ol1, wrap180(on1), dlo, dla, c1, li1))
    print(f"CLEAN CONSECUTIVE-DAY DELTA(obs-dr) ROWS: {len(clean_delta):,}")

    # ── Check 5 PREREG positive-control ocean-current regions ───────────
    # Bounding boxes: (name, lat_min, lat_max, lon_min, lon_max, expect_sign_e, expect_sign_n)
    REGIONS = [
        ("Agulhas Current",              -39, -28,  16,  36, -1, -1),
        ("North Equatorial (Atl)",         6,  20, -65, -20, -1,  0),
        ("South Equatorial (Atl)",       -18,   2, -40,  10, -1,  0),
        ("South Equatorial (Ind)",       -20,  -8,  50, 105, -1,  0),
        ("Gulf Stream / N Atl Drift",     32,  44, -76, -40, +1, +1),
        ("Roaring Forties / S Indian",   -52, -38,  20, 120, +1,  0),
        ("Canary Current (E N-Atl)",      15,  32, -25, -10, -1, -1),
        ("Benguela Current (E S-Atl)",   -34, -18,   4,  18, -1, +1),
    ]

    def eval_regions(pts, label, lon_idx=1, lat_idx=0, u_idx=2, v_idx=3):
        out = {}
        print(f"\n=== REGION CHECK ({label}, N={len(pts):,}) ===")
        for name, la0, la1, lo0, lo1, exp_e, exp_n in REGIONS:
            us, vs = [], []
            for p in pts:
                la, lo = p[lat_idx], p[lon_idx]
                if la0 <= la <= la1 and lo0 <= lo <= lo1:
                    us.append(p[u_idx])
                    vs.append(p[v_idx])
            if len(us) < 20:
                out[name] = {"n": len(us), "insufficient": True}
                print(f"  {name:30s} n={len(us):5d}  INSUFFICIENT")
                continue
            ua, va = np.array(us), np.array(vs)
            mu, mv = float(ua.mean()), float(va.mean())
            su, sv = float(ua.std(ddof=1) / math.sqrt(len(ua))), float(va.std(ddof=1) / math.sqrt(len(va)))
            med_u, med_v = float(np.median(ua)), float(np.median(va))
            ang = (math.degrees(math.atan2(mu, mv)) + 360.0) % 360.0  # compass bearing TOWARDS
            spd_kt = math.hypot(mu, mv) / 24.0
            sign_e_ok = (exp_e == 0) or (np.sign(mu) == exp_e)
            sign_n_ok = (exp_n == 0) or (np.sign(mv) == exp_n)
            out[name] = {
                "n": len(us),
                "mean_E_nm_day": round(mu, 2), "se_E": round(su, 2), "med_E": round(med_u, 2),
                "mean_N_nm_day": round(mv, 2), "se_N": round(sv, 2), "med_N": round(med_v, 2),
                "mean_spd_knots": round(spd_kt, 3),
                "bearing_deg": round(ang, 1),
                "z_E": round(mu / max(su, 1e-9), 2),
                "z_N": round(mv / max(sv, 1e-9), 2),
                "expected_sign_match": bool(sign_e_ok and sign_n_ok),
            }
            tag = "PASS" if (sign_e_ok and sign_n_ok) else "FAIL"
            print(f"  {name:30s} n={len(us):6d}  E={mu:+6.2f}±{su:.2f} (z={mu/max(su,1e-9):+6.1f})  N={mv:+6.2f}±{sv:.2f} (z={mv/max(sv,1e-9):+6.1f})  spd={spd_kt:.2f}kt brg={ang:5.1f}°  [{tag}]")
        return out

    reg_raw = eval_regions(clean_raw, "RAW obs-dr (|res|<=2.5deg)")
    reg_raw_uk = eval_regions([p for p in clean_raw if p[5] == "UK"], "RAW UK only")
    reg_raw_nl = eval_regions([p for p in clean_raw if p[5] == "NL"], "RAW NL only")
    reg_raw_es = eval_regions([p for p in clean_raw if p[5] == "ES"], "RAW ES only")
    reg_delta = eval_regions(clean_delta, "CONSECUTIVE-DAY DELTA(obs-dr)")

    # ── Build 4°×4° global grid on RAW obs-dr (using ALL clean_raw) ──────
    # Also check strict subset LonInd in ('2','4','6')? No, report full + stratified!
    cells = defaultdict(list)
    for glat, glon, u, v, yr, c1, li, decl in clean_raw:
        ilat = int(math.floor((glat + 90.0) / 4.0)) * 4 - 90 + 2
        ilon = int(math.floor((glon + 180.0) / 4.0)) * 4 - 180 + 2
        cells[(ilat, ilon)].append((u, v))

    grid = []
    cell_means = []
    for (clat, clon), vals in sorted(cells.items()):
        if len(vals) < 25:
            continue
        arr = np.array(vals)
        mu, mv = float(arr[:, 0].mean()), float(arr[:, 1].mean())
        med_u, med_v = float(np.median(arr[:, 0])), float(np.median(arr[:, 1]))
        se_u = float(arr[:, 0].std(ddof=1) / math.sqrt(len(vals)))
        se_v = float(arr[:, 1].std(ddof=1) / math.sqrt(len(vals)))
        mag = math.hypot(mu, mv)
        grid.append({
            "lat": clat, "lon": clon, "n": len(vals),
            "mean_u_nm": round(mu, 2), "mean_v_nm": round(mv, 2),
            "med_u_nm": round(med_u, 2), "med_v_nm": round(med_v, 2),
            "se_u": round(se_u, 2), "se_v": round(se_v, 2),
            "speed_kt": round(mag / 24.0, 3),
            "snr": round(mag / max(math.hypot(se_u, se_v), 1e-9), 2),
        })
        cell_means.append((clat, clon, mu, mv, len(vals)))

    # ── 500 spatial-permutation null control ─────────────────────────────
    # Measure mean magnitude of regional vectors vs shuffling (u, v) across clean_raw
    # Fast vectorized permutation on clean_raw subset of occupied cells (min N=25)
    occ_keys = set((g["lat"], g["lon"]) for g in grid)
    occ_idx = []
    us_all, vs_all = [], []
    cell_list = sorted(occ_keys)
    key_to_cid = {k: i for i, k in enumerate(cell_list)}
    for glat, glon, u, v, yr, c1, li, decl in clean_raw:
        k = (int(math.floor((glat + 90.0) / 4.0)) * 4 - 90 + 2,
             int(math.floor((glon + 180.0) / 4.0)) * 4 - 180 + 2)
        if k in key_to_cid:
            occ_idx.append(key_to_cid[k])
            us_all.append(u)
            vs_all.append(v)
    cid_arr = np.array(occ_idx, dtype=np.int32)
    u_arr = np.array(us_all, dtype=np.float64)
    v_arr = np.array(vs_all, dtype=np.float64)
    n_cells = len(cell_list)
    c_counts = np.bincount(cid_arr, minlength=n_cells).astype(np.float64)
    obs_su = np.bincount(cid_arr, weights=u_arr, minlength=n_cells) / c_counts
    obs_sv = np.bincount(cid_arr, weights=v_arr, minlength=n_cells) / c_counts
    obs_mean_mag = float(np.mean(np.hypot(obs_su, obs_sv)))
    # Also global mean vector (check for systematic eastward/westward bias!)
    global_bias = {"mean_u_nm": round(float(u_arr.mean()), 3), "mean_v_nm": round(float(v_arr.mean()), 3),
                   "med_u_nm": round(float(np.median(u_arr)), 3), "med_v_nm": round(float(np.median(v_arr)), 3)}

    # Subtract global mean before shuffling so we test TRUE SPATIAL PATTERN beyond any bias
    uc, vc = u_arr - u_arr.mean(), v_arr - v_arr.mean()
    obs_su_c = np.bincount(cid_arr, weights=uc, minlength=n_cells) / c_counts
    obs_sv_c = np.bincount(cid_arr, weights=vc, minlength=n_cells) / c_counts
    obs_pat_mag = float(np.mean(np.hypot(obs_su_c, obs_sv_c)))

    nprng = np.random.default_rng(20261222)
    null_mags = []
    for _ in range(500):
        perm = nprng.permutation(len(uc))
        pu = np.bincount(cid_arr, weights=uc[perm], minlength=n_cells) / c_counts
        pv = np.bincount(cid_arr, weights=vc[perm], minlength=n_cells) / c_counts
        null_mags.append(float(np.mean(np.hypot(pu, pv))))
    nm = np.array(null_mags)
    null_res = {
        "n_cells_min25": n_cells,
        "n_obs_in_cells": int(len(uc)),
        "obs_mean_cell_vector_mag_nm": round(obs_mean_mag, 3),
        "obs_centered_spatial_mag_nm": round(obs_pat_mag, 3),
        "null_500_mean_nm": round(float(nm.mean()), 3),
        "null_500_sd_nm": round(float(nm.std()), 3),
        "null_500_max_nm": round(float(nm.max()), 3),
        "z_score_spatial_coherence": round(float((obs_pat_mag - nm.mean()) / max(nm.std(), 1e-9)), 2),
        "exceed_count": int((nm >= obs_pat_mag).sum()),
    }
    print("\nGLOBAL BIAS:", global_bias)
    print("SPATIAL NULL (500 perms, centered):", json.dumps(null_res, indent=2))

    # Declination confound correlation check
    decl_u, decl_d = [], []
    for glat, glon, u, v, yr, c1, li, decl in clean_raw:
        if decl is not None and abs(decl) <= 60:
            decl_u.append(u)
            decl_d.append(decl)
    decl_corr = None
    if len(decl_u) >= 100:
        decl_corr = {"n": len(decl_u), "corr_u_vs_decl": round(float(np.corrcoef(decl_u, decl_d)[0, 1]), 4)}
    print("DECLINATION CHECK:", decl_corr)

    summary = {
        "counts": dict(counts),
        "by_nat_both": dict(by_nat_both.most_common(12)),
        "by_era_both": dict(sorted(by_era_both.items())),
        "by_lonind_both": dict(by_lonind_both.most_common(10)),
        "by_latind_both": dict(by_latind_both.most_common(10)),
        "h2_autocorr_by_nat": autocorr_by_nat,
        "h2_autocorr_by_lonind": autocorr_by_lonind,
        "current_dir_ground_truth": cur_check,
        "clean_raw_n": len(clean_raw),
        "rejected_jump_gt_2p5deg": rejected_jump,
        "clean_delta_n": len(clean_delta),
        "global_bias": global_bias,
        "spatial_null_500": null_res,
        "decl_check": decl_corr,
        "regions_raw_all": reg_raw,
        "regions_raw_uk": reg_raw_uk,
        "regions_raw_nl": reg_raw_nl,
        "regions_raw_es": reg_raw_es,
        "regions_delta_all": reg_delta,
    }
    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    OUT_GRID.write_text(json.dumps(grid, indent=2), encoding="utf-8")
    print(f"\nSAVED {OUT_JSON} and {OUT_GRID} ({len(grid)} grid cells)")

if __name__ == "__main__":
    main()
