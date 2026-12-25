#!/usr/bin/env python3
"""Deconfound chip-log calibration bias from real ocean currents via WITHIN-CELL heading flips,
plus measure cumulative longitude drift collapse by era & nationality (1750-1855)."""
import csv, gzip, json, math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import numpy as np

INP = Path(__file__).resolve().parent / "cliwoc_nav.tsv.gz"
OUT_JSON = Path(__file__).resolve().parent / "unconfounded_results.json"

def parse_dms(d, m, s, h, is_lat):
    if not d or not h: return None
    hu = h.strip().upper()
    if hu not in (("N", "S") if is_lat else ("E", "W")): return None
    try:
        v = float(d) + (float(m) if m else 0.0)/60.0 + (float(s) if s else 0.0)/3600.0
    except ValueError: return None
    if (is_lat and v > 90) or (not is_lat and v > 360): return None
    return -v if hu in ("S", "W") else v

def wrap180(x): return (x + 180.0) % 360.0 - 180.0
def pf(s):
    try: return float(s) if s else None
    except ValueError: return None
def pi(s):
    try: return int(float(s)) if s else None
    except ValueError: return None

def main():
    voy = defaultdict(list)
    era_cum_abs = defaultdict(list)
    with gzip.open(INP, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            anc = (row.get("Anchored") or "").strip()
            if anc and anc != "0": continue
            yr, mo, dy = pi(row.get("Year") or row.get("YR")), pi(row.get("Month") or row.get("MO")), pi(row.get("Day") or row.get("DY"))
            olat = parse_dms(row["LatDeg"], row["LatMin"], row["LatSec"], row["LatHem"], True)
            olon = parse_dms(row["LongDeg"], row["LongMin"], row["LongSec"], row["LongHem"], False)
            dlat = parse_dms(row["drLatDeg"], row["drLatMin"], row["drLatSec"], row["drLatHem"], True)
            dlon = parse_dms(row["drLongDeg"], row["drLongMin"], row["drLongSec"], row["drLongHem"], False)
            glat, glon = pf(row.get("latitude")), pf(row.get("longitude"))
            ship = (row.get("ShipName") or "").strip()
            vini = (row.get("VoyageIni") or "").strip()
            c1 = (row.get("C1") or "").strip()
            zm = (row.get("ZeroMeridian") or "").strip().upper()
            li = (row.get("LonInd") or "").strip()
            ai = (row.get("LatInd") or "").strip()
            if None in (olat, olon, dlat, dlon, glat, glon, yr, mo, dy) or not ship: continue
            try: od = date(yr, mo, dy).toordinal()
            except ValueError: continue
            cos_p = max(math.cos(math.radians(glat)), 0.05)
            res_n = (olat - dlat) * 60.0
            res_e = wrap180(olon - dlon) * 60.0 * cos_p
            if abs(res_e) < 600 and abs(res_n) < 300 and 1750 <= yr <= 1855:
                era_cum_abs[yr // 10 * 10].append((abs(res_e), res_e, c1, li))
            voy[(c1, ship, vini, zm)].append((od, glat, glon, res_n, res_e, li, ai, yr))

    # Build strict daily steps with DR-based displacement (NO current endogeneity!)
    # dr_step_e = ship_e - dlo  (exact ship displacement as logged by DEAD RECKONING itself!)
    steps = []
    for (c1, ship, vini, zm), seq in voy.items():
        seq.sort(key=lambda t: t[0])
        for i in range(1, len(seq)):
            t0, t1 = seq[i-1], seq[i]
            if t1[0] - t0[0] != 1 or t0[5] != t1[5] or t0[6] != t1[6]: continue
            dlo, dla = t1[4] - t0[4], t1[3] - t0[3]
            if abs(dlo) > 60 or abs(dla) > 60: continue
            cos_p = max(math.cos(math.radians(0.5*(t0[1]+t1[1]))), 0.05)
            ship_n = (t1[1] - t0[1]) * 60.0
            ship_e = wrap180(t1[2] - t0[2]) * 60.0 * cos_p
            # DR-logged displacement: exact! (obs_t - dr_t) - (obs_{t-1} - dr_{t-1}) = ship_disp - dr_disp
            dr_e = ship_e - dlo
            dr_n = ship_n - dla
            dist_dr = math.hypot(dr_e, dr_n)
            if 10.0 <= dist_dr <= 280.0:
                steps.append((t1[1], t1[2], dlo, dla, dr_e, dr_n, ship_e, ship_n, t1[7], c1, t1[5]))

    # 1. Fixed-Effects (within 5°x5° cell!) regression: dlo_ij - mean_i(dlo) = b * (dr_e_ij - mean_i(dr_e))
    #    Completely cancels the ocean current inside every 5°x5° cell!
    #    AND ALSO estimate using ship heading sign indicator (dr_e > 0 vs dr_e < 0) to compare!
    cells = defaultdict(list)
    for s in steps:
        ck = (int(math.floor((s[0]+90)/5))*5-90+2.5, int(math.floor((s[1]+180)/5))*5-180+2.5)
        cells[ck].append(s)

    fe_dlo, fe_dre, fe_dla, fe_drn = [], [], [], []
    cell_two_way = []  # cells with >=10 E-bound AND >=10 W-bound!
    for ck, rows in cells.items():
        if len(rows) < 10: continue
        mdlo = np.mean([r[2] for r in rows]); mdre = np.mean([r[4] for r in rows])
        mdla = np.mean([r[3] for r in rows]); mdrn = np.mean([r[5] for r in rows])
        for r in rows:
            fe_dlo.append(r[2]-mdlo); fe_dre.append(r[4]-mdre)
            fe_dla.append(r[3]-mdla); fe_drn.append(r[5]-mdrn)
        eb = [r for r in rows if r[4] > 20]
        wb = [r for r in rows if r[4] < -20]
        if len(eb) >= 10 and len(wb) >= 10:
            eu, wu = np.mean([r[2] for r in eb]), np.mean([r[2] for r in wb])
            ed, wd = np.mean([r[4] for r in eb]), np.mean([r[4] for r in wb])
            # Simple linear algebra: eu = c + b*ed, wu = c + b*wd => b = (eu-wu)/(ed-wd), c = eu - b*ed
            b_cell = (eu - wu) / (ed - wd)
            c_cell = eu - b_cell * ed
            cell_two_way.append((ck[0], ck[1], len(eb), len(wb), float(b_cell), float(c_cell), float(eu), float(wu)))

    fe_dre_a, fe_dlo_a = np.array(fe_dre), np.array(fe_dlo)
    fe_drn_a, fe_dla_a = np.array(fe_drn), np.array(fe_dla)
    b_fe_e = float(np.dot(fe_dre_a, fe_dlo_a) / np.dot(fe_dre_a, fe_dre_a))
    b_fe_n = float(np.dot(fe_drn_a, fe_dla_a) / np.dot(fe_drn_a, fe_drn_a))
    # Standard error of fixed-effects slope
    res_e = fe_dlo_a - b_fe_e * fe_dre_a
    se_be = float(math.sqrt(np.sum(res_e**2) / (len(res_e) - len(cells)) / np.sum(fe_dre_a**2)))
    res_n = fe_dla_a - b_fe_n * fe_drn_a
    se_bn = float(math.sqrt(np.sum(res_n**2) / (len(res_n) - len(cells)) / np.sum(fe_drn_a**2)))

    # 2. Check the EXACT physical prediction: pure chip-log speed error predicts b_E == b_N!
    #    Check TWO-WAY cells median b_cell!
    two_way_b = np.array([t[4] for t in cell_two_way]) if cell_two_way else np.array([])
    print(f"STEPS (DR-displacement 10..280 nm): {len(steps):,}")
    print(f"\n=== WITHIN-CELL FIXED-EFFECTS (TRUE CHIP-LOG SPEED BIAS, CURRENTS CANCELLED!) ===")
    print(f"  b_E (longitude, using dr_e): {b_fe_e:+.5f} ± {se_be:.5f}  (t = {b_fe_e/se_be:+.2f})  -> {b_fe_e*100:+.2f}% speed bias!")
    print(f"  b_N (latitude,  using dr_n): {b_fe_n:+.5f} ± {se_bn:.5f}  (t = {b_fe_n/se_bn:+.2f})  -> {b_fe_n*100:+.2f}% speed bias!")
    print(f"  Two-way 5° cells (n_E>=10 AND n_W>=10): {len(cell_two_way)} cells")
    if len(cell_two_way):
        print(f"    median b_E_cell: {np.median(two_way_b)*100:+.2f}% (IQR {np.percentile(two_way_b,25)*100:+.2f}% to {np.percentile(two_way_b,75)*100:+.2f}%)")

    # 3. Also check b_E across ERAS (did 1820s-1850s ships fix their chip-log bias vs 1790s-1810s?)
    print("\n=== WITHIN-CELL CHIP-LOG BIAS b_E BY DECADE ===")
    by_dec = {}
    for dec_start in (1780, 1800, 1820, 1830, 1840):
        dec_end = dec_start + (19 if dec_start in (1780, 1800) else 9)
        sub = [s for s in steps if dec_start <= s[8] <= dec_end]
        if len(sub) < 300: continue
        cc = defaultdict(list)
        for s in sub:
            cc[(int(math.floor((s[0]+90)/5))*5-90+2.5, int(math.floor((s[1]+180)/5))*5-180+2.5)].append(s)
        dx, dy = [], []
        for rows in cc.values():
            if len(rows) < 5: continue
            mx, my = np.mean([r[4] for r in rows]), np.mean([r[2] for r in rows])
            for r in rows:
                dx.append(r[4]-mx); dy.append(r[2]-my)
        xa, ya = np.array(dx), np.array(dy)
        b = float(np.dot(xa, ya) / np.dot(xa, xa))
        se = float(math.sqrt(np.sum((ya - b*xa)**2) / max(len(xa)-len(cc), 1) / np.sum(xa**2)))
        by_dec[f"{dec_start}-{dec_end}"] = {"n": len(sub), "b_pct": round(b*100, 2), "se_pct": round(se*100, 2)}
        print(f"  {dec_start}-{dec_end}: n={len(sub):5d}  b_E = {b*100:+.2f}% ± {se*100:.2f}%")

    # 4. Now compute PURE RESIDUAL CURRENTS subtracting the UNCONFOUNDED fixed-effects b_fe_e, b_fe_n!
    #    u_curr = dlo - b_fe_e * dr_e,  v_curr = dla - b_fe_n * dr_n
    #    CHECK IF THE GULF STREAM, AGULHAS, EQ, AND ROARING FORTIES ALL POP WITH TRUE SIGNS!
    REGIONS = [
        ("North Equatorial (Atl)",       6,  20, -65, -20, -1,  0),
        ("South Equatorial (Atl)",     -18,   2, -40,  10, -1,  0),
        ("South Equatorial (Ind)",     -20,  -8,  50, 105, -1,  0),
        ("Agulhas / Cape",             -39, -28,  16,  36, -1, -1),
        ("Roaring Forties (S Ind)",    -52, -38,  20, 120, +1,  0),
        ("Gulf Stream / N Atl Drift",   32,  44, -76, -40, +1, +1),
        ("N Atlantic Westerlies",       38,  54, -45,  -8, +1,  0),
        ("Canary Current",              15,  32, -25, -10, -1, -1),
    ]
    print(f"\n=== DECONFOUNDED RESIDUAL CURRENTS (subtracting ONLY within-cell b_E={b_fe_e*100:+.2f}%, b_N={b_fe_n*100:+.2f}%) ===")
    reg_out = {}
    for name, la0, la1, lo0, lo1, ee, en in REGIONS:
        sub = [s for s in steps if la0 <= s[0] <= la1 and lo0 <= s[1] <= lo1]
        if len(sub) < 30: continue
        # Test BOTH raw fixed-effect (separate b_E, b_N) AND isotropic b_iso = b_fe_n!
        u_sep = np.array([s[2] - b_fe_e * s[4] for s in sub])
        v_sep = np.array([s[3] - b_fe_n * s[5] for s in sub])
        u_raw = np.array([s[2] for s in sub])
        v_raw = np.array([s[3] for s in sub])
        mu, mv = float(u_sep.mean()), float(v_sep.mean())
        su, sv = float(u_sep.std(ddof=1)/math.sqrt(len(sub))), float(v_sep.std(ddof=1)/math.sqrt(len(sub)))
        # ALSO check exact symmetric two-way average: 0.5*(mean_E + mean_W) if both exist
        eb = [s[2] - b_fe_e * s[4] for s in sub if s[4] > 20]
        wb = [s[2] - b_fe_e * s[4] for s in sub if s[4] < -20]
        eb_s = f"{np.mean(eb):+.2f} (n={len(eb)})" if len(eb) >= 15 else "—"
        wb_s = f"{np.mean(wb):+.2f} (n={len(wb)})" if len(wb) >= 15 else "—"
        ok = ((ee == 0) or (np.sign(mu) == ee)) and ((en == 0) or (np.sign(mv) == en))
        print(f"  {name:27s} n={len(sub):4d} | E={mu:+6.2f}±{su:.2f} (z={mu/su:+5.1f}) N={mv:+6.2f}±{sv:.2f} (z={mv/sv:+5.1f}) | E-bnd={eb_s:14s} W-bnd={wb_s:14s} [{'PASS' if ok else 'MIX'}]")
        reg_out[name] = {
            "n": len(sub), "raw_E": round(float(u_raw.mean()), 2), "raw_N": round(float(v_raw.mean()), 2),
            "corr_E": round(mu, 2), "se_E": round(su, 2), "z_E": round(mu/su, 2),
            "corr_N": round(mv, 2), "se_N": round(sv, 2), "z_N": round(mv/sv, 2),
            "med_corr_E": round(float(np.median(u_sep)), 2), "med_corr_N": round(float(np.median(v_sep)), 2),
            "e_bound_corr_E": round(float(np.mean(eb)), 2) if len(eb) >= 15 else None,
            "w_bound_corr_E": round(float(np.mean(wb)), 2) if len(wb) >= 15 else None,
            "sign_match": bool(ok),
        }

    # 5. Cumulative |obs - dr| median by decade (all paired voyages)
    print("\n=== CUMULATIVE |Long - drLong| ERROR BY DECADE (nm) ===")
    dec_cum = {}
    for dec, vals in sorted(era_cum_abs.items()):
        if len(vals) < 50: continue
        a = np.array([v[0] for v in vals])
        dec_cum[str(dec)] = {"n": len(vals), "med_abs_nm": round(float(np.median(a)), 1), "p75_abs_nm": round(float(np.percentile(a, 75)), 1), "p90_abs_nm": round(float(np.percentile(a, 90)), 1)}
        print(f"  {dec}s: n={len(vals):5d}  median={np.median(a):5.1f} nm  p75={np.percentile(a,75):5.1f} nm  p90={np.percentile(a,90):5.1f} nm")

    # 6. Check PURE raw dlo inside two-way cells: save ALL cell_two_way for audit!
    two_way_list = [
        {"lat": t[0], "lon": t[1], "n_e": t[2], "n_w": t[3],
         "b_cell_pct": round(t[4]*100, 2), "c_curr_nm_day": round(t[5], 2),
         "e_bound_mean": round(t[6], 2), "w_bound_mean": round(t[7], 2)}
        for t in cell_two_way
    ]

    OUT_JSON.write_text(json.dumps({
        "n_steps": len(steps),
        "b_fe_E": round(b_fe_e, 5), "se_fe_E": round(se_be, 5), "t_fe_E": round(b_fe_e/se_be, 2),
        "b_fe_N": round(b_fe_n, 5), "se_fe_N": round(se_bn, 5), "t_fe_N": round(b_fe_n/se_bn, 2),
        "n_two_way_cells": len(cell_two_way),
        "two_way_median_b_pct": round(float(np.median(two_way_b))*100, 2) if len(two_way_b) else None,
        "b_E_by_decade": by_dec,
        "regions_deconfounded": reg_out,
        "cum_abs_lon_by_decade": dec_cum,
        "two_way_cells": two_way_list,
    }, indent=2), encoding="utf-8")
    print(f"\nSAVED {OUT_JSON}")

if __name__ == "__main__":
    main()
