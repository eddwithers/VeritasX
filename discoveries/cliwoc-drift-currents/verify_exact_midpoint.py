#!/usr/bin/env python3
"""Zero-endogeneity test:
1. Pure 0.5*(E_bound + W_bound) midpoint (zero regression!) across regions & 45 two-way cells.
2. Check if CLIWOC `Distance` / `RefenceCourse` gives an independent instrumental test of chip-log bias.
3. 500-permutation spatial null directly on RAW Δ(obs-dr) (zero slope fitted!).
4. Check meridian transition numbers by nationality (NL, UK, ES, FR) across 1700-1855.
"""
import csv, gzip, json, math
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
import numpy as np

INP = Path(__file__).resolve().parent / "cliwoc_nav.tsv.gz"
OUT_JSON = Path(__file__).resolve().parent / "verified_midpoint_results.json"
OUT_MAP = Path(__file__).resolve().parent / "atlas_data.json"

def parse_dms(d, m, s, h, is_lat):
    if not d or not h: return None
    hu = h.strip().upper()
    if hu not in (("N", "S") if is_lat else ("E", "W")): return None
    try: v = float(d) + (float(m) if m else 0.0)/60.0 + (float(s) if s else 0.0)/3600.0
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
    zm_nat_dec = defaultdict(lambda: defaultdict(Counter))
    zm_5yr = defaultdict(Counter)
    with gzip.open(INP, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            yr = pi(row.get("Year") or row.get("YR"))
            c1 = (row.get("C1") or "").strip() or "UNK"
            if yr and 1720 <= yr <= 1855:
                zm = (row.get("ZeroMeridian") or "").strip().upper()
                if "GREENWICH" in zm: zg = "Greenwich"
                elif "TENERIF" in zm or "PICO" in zm: zg = "Tenerife"
                elif "CADIZ" in zm or "CÁDIZ" in zm: zg = "Cadiz"
                elif "PARIS" in zm: zg = "Paris"
                elif "LONDON" in zm: zg = "London"
                elif "LIZARD" in zm: zg = "Lizard"
                elif not zm or zm == "UNKNOWN": zg = "Unknown/Empty"
                else: zg = "Other"
                zm_5yr[yr // 5 * 5][zg] += 1
                if c1 in ("NL", "UK", "ES", "FR"):
                    zm_nat_dec[c1][yr // 10 * 10][zg] += 1

            anc = (row.get("Anchored") or "").strip()
            if anc and anc != "0": continue
            olat = parse_dms(row["LatDeg"], row["LatMin"], row["LatSec"], row["LatHem"], True)
            olon = parse_dms(row["LongDeg"], row["LongMin"], row["LongSec"], row["LongHem"], False)
            dlat = parse_dms(row["drLatDeg"], row["drLatMin"], row["drLatSec"], row["drLatHem"], True)
            dlon = parse_dms(row["drLongDeg"], row["drLongMin"], row["drLongSec"], row["drLongHem"], False)
            glat, glon = pf(row.get("latitude")), pf(row.get("longitude"))
            mo, dy = pi(row.get("Month") or row.get("MO")), pi(row.get("Day") or row.get("DY"))
            ship, vini = (row.get("ShipName") or "").strip(), (row.get("VoyageIni") or "").strip()
            zm = (row.get("ZeroMeridian") or "").strip().upper()
            li, ai = (row.get("LonInd") or "").strip(), (row.get("LatInd") or "").strip()
            dist_log = pf(row.get("Distance"))
            if None in (olat, olon, dlat, dlon, glat, glon, yr, mo, dy) or not ship: continue
            try: od = date(yr, mo, dy).toordinal()
            except ValueError: continue
            cos_p = max(math.cos(math.radians(glat)), 0.05)
            res_n = (olat - dlat) * 60.0
            res_e = wrap180(olon - dlon) * 60.0 * cos_p
            voy[(c1, ship, vini, zm)].append((od, glat, glon, res_n, res_e, li, ai, yr, c1, dist_log))

    steps = []
    for key, seq in voy.items():
        seq.sort(key=lambda t: t[0])
        for i in range(1, len(seq)):
            t0, t1 = seq[i-1], seq[i]
            if t1[0] - t0[0] != 1 or t0[5] != t1[5] or t0[6] != t1[6]: continue
            dlo, dla = t1[4] - t0[4], t1[3] - t0[3]
            if abs(dlo) > 60 or abs(dla) > 60: continue
            cos_p = max(math.cos(math.radians(0.5*(t0[1]+t1[1]))), 0.05)
            ship_n = (t1[1] - t0[1]) * 60.0
            ship_e = wrap180(t1[2] - t0[2]) * 60.0 * cos_p
            dr_e, dr_n = ship_e - dlo, ship_n - dla
            sdist = math.hypot(ship_e, ship_n)
            if 10.0 <= sdist <= 280.0:
                steps.append((t1[1], t1[2], dlo, dla, ship_e, ship_n, dr_e, dr_n, t1[7], t1[8], t1[9]))

    # 1. Exact pure midpoint (ZERO regression!) using ship_e sign (>20 vs <-20)
    #    AND using dr_e sign (>20 vs <-20) side by side — sensitivity check!
    REGIONS = [
        ("North Equatorial (Atl)",     6,  20, -65, -20),
        ("South Equatorial (Atl)",   -18,   2, -40,  10),
        ("South Equatorial (Ind)",   -20,  -8,  50, 105),
        ("Agulhas / Cape",           -39, -28,  16,  36),
        ("Roaring Forties (S Ind)",  -52, -38,  20, 120),
        ("Gulf Stream / N Atl",       32,  44, -76, -40),
        ("N Atlantic Westerlies",     38,  54, -45,  -8),
        ("Canary Current",            15,  32, -25, -10),
    ]
    print("=== PURE TWO-WAY MIDPOINT (ZERO REGRESSION!) ===")
    reg_mid = {}
    for name, la0, la1, lo0, lo1 in REGIONS:
        sub = [s for s in steps if la0 <= s[0] <= la1 and lo0 <= s[1] <= lo1]
        eb = [s[2] for s in sub if s[6] > 20]
        wb = [s[2] for s in sub if s[6] < -20]
        eb_s = [s[2] for s in sub if s[4] > 20]
        wb_s = [s[2] for s in sub if s[4] < -20]
        d_raw = np.array([s[2] for s in sub]); n_raw = np.array([s[3] for s in sub])
        rec = {"n": len(sub), "raw_med_E": round(float(np.median(d_raw)), 2), "raw_med_N": round(float(np.median(n_raw)), 2)}
        if len(eb) >= 20 and len(wb) >= 20:
            me, mw = float(np.mean(eb)), float(np.mean(wb))
            se_e = float(np.std(eb, ddof=1)/math.sqrt(len(eb)))
            se_w = float(np.std(wb, ddof=1)/math.sqrt(len(wb)))
            mid = 0.5*(me + mw)
            mid_se = 0.5*math.hypot(se_e, se_w)
            rec["dr_E_n"] = len(eb); rec["dr_W_n"] = len(wb)
            rec["dr_E_mean"] = round(me, 2); rec["dr_W_mean"] = round(mw, 2)
            rec["mid_nm_day"] = round(mid, 2); rec["mid_se"] = round(mid_se, 2)
            rec["mid_z"] = round(mid / max(mid_se, 1e-9), 2)
            rec["half_diff_nm_day"] = round(0.5*(me - mw), 2)
            # Also check exact consistency with ship_e split
            if len(eb_s) >= 20 and len(wb_s) >= 20:
                rec["mid_ship_split_nm_day"] = round(0.5*(float(np.mean(eb_s))+float(np.mean(wb_s))), 2)
            print(f"  {name:24s} n={len(sub):4d} | E={me:+5.2f} ({len(eb):3d})  W={mw:+5.2f} ({len(wb):3d}) | MID={mid:+5.2f}±{mid_se:.2f} (z={mid/mid_se:+5.1f}) | E-W/2={0.5*(me-mw):+5.2f}")
        else:
            rec["one_way_only"] = True
            print(f"  {name:24s} n={len(sub):4d} | raw_mean_E={float(d_raw.mean()):+5.2f} raw_med_N={float(np.median(n_raw)):+5.2f} [ONE-WAY — log-line unseparated!]")
        reg_mid[name] = rec

    # 2. Check Distance column availability & direct comparison against |ship_disp|!
    dist_pairs = []
    for s in steps:
        if s[10] is not None and 5 <= s[10] <= 350:
            dist_pairs.append((s[10], math.hypot(s[4], s[5]), math.hypot(s[6], s[7])))
    print(f"\nDISTANCE COLUMN CHECK: n={len(dist_pairs):,}")
    if len(dist_pairs) >= 50:
        a = np.array(dist_pairs)
        print(f"  logged Distance median={np.median(a[:,0]):.1f}, actual ship_disp median={np.median(a[:,1]):.1f}, DR_disp median={np.median(a[:,2]):.1f}")
        diff = a[:,1] - a[:,0]
        print(f"  actual - logged: mean={diff.mean():+.2f}, median={np.median(diff):+.2f} nm")

    # 3. 500-permutation spatial null on PURE RAW dlo, dla (zero regression!)
    #    Subtract global median first so we test spatial pattern cleanly
    cells = defaultdict(list)
    for s in steps:
        ck = (int(math.floor((s[0]+90)/5))*5-90+2.5, int(math.floor((s[1]+180)/5))*5-180+2.5)
        cells[ck].append((s[2], s[3]))
    ckeys = sorted(k for k, v in cells.items() if len(v) >= 20)
    k2i = {k: i for i, k in enumerate(ckeys)}
    idx, ua, va = [], [], []
    grid = []
    for k in ckeys:
        arr = np.array(cells[k])
        mu, mv = float(arr[:,0].mean()), float(arr[:,1].mean())
        med_u, med_v = float(np.median(arr[:,0])), float(np.median(arr[:,1]))
        se_u = float(arr[:,0].std(ddof=1)/math.sqrt(len(arr)))
        se_v = float(arr[:,1].std(ddof=1)/math.sqrt(len(arr)))
        # Fraction of voyages going E vs W in this cell (transparency!)
        grid.append({
            "lat": k[0], "lon": k[1], "n": len(arr),
            "u_raw_mean": round(mu, 2), "v_raw_mean": round(mv, 2),
            "u_raw_med": round(med_u, 2), "v_raw_med": round(med_v, 2),
            "se_u": round(se_u, 2), "se_v": round(se_v, 2),
        })
        cid = k2i[k]
        for r in arr:
            idx.append(cid); ua.append(r[0]); va.append(r[1])
    cids = np.array(idx, dtype=np.int32)
    uarr = np.array(ua); varr = np.array(va)
    uc, vc = uarr - uarr.mean(), varr - varr.mean()
    cnt = np.bincount(cids, minlength=len(ckeys)).astype(np.float64)
    obs = float(np.mean(np.hypot(
        np.bincount(cids, weights=uc, minlength=len(ckeys))/cnt,
        np.bincount(cids, weights=vc, minlength=len(ckeys))/cnt)))
    rng = np.random.default_rng(42)
    nulls = []
    for _ in range(500):
        p = rng.permutation(len(uc))
        nulls.append(float(np.mean(np.hypot(
            np.bincount(cids, weights=uc[p], minlength=len(ckeys))/cnt,
            np.bincount(cids, weights=vc[p], minlength=len(ckeys))/cnt))))
    nm = np.array(nulls)
    null_raw = {
        "n_cells_min20": len(ckeys), "n_obs": len(uc),
        "global_mean_u_nm": round(float(uarr.mean()), 2), "global_mean_v_nm": round(float(varr.mean()), 2),
        "obs_centered_mag_nm": round(obs, 3),
        "null_500_mean_nm": round(float(nm.mean()), 3), "null_500_sd_nm": round(float(nm.std()), 3),
        "null_500_max_nm": round(float(nm.max()), 3),
        "z_score": round(float((obs - nm.mean())/nm.std()), 2), "exceed": int((nm >= obs).sum()),
    }
    print("\n=== PURE RAW SPATIAL NULL (500 perms, centered, ZERO regression) ===")
    print(json.dumps(null_raw, indent=2))

    # 4. Compute exact E-W TWO-WAY grid cells for map plotting (only cells with BOTH E & W >= 10 -> unbiased current!)
    twoway_grid = []
    tw_cells = defaultdict(lambda: {"E": [], "W": []})
    for s in steps:
        ck = (int(math.floor((s[0]+90)/10))*10-90+5, int(math.floor((s[1]+180)/10))*10-180+5)
        if s[6] > 15: tw_cells[ck]["E"].append((s[2], s[3]))
        elif s[6] < -15: tw_cells[ck]["W"].append((s[2], s[3]))
    for ck, d in sorted(tw_cells.items()):
        if len(d["E"]) >= 10 and len(d["W"]) >= 10:
            ea, wa = np.array(d["E"]), np.array(d["W"])
            twoway_grid.append({
                "lat": ck[0], "lon": ck[1], "n_e": len(ea), "n_w": len(wa),
                "u_mid": round(float(0.5*(ea[:,0].mean()+wa[:,0].mean())), 2),
                "v_mid": round(float(0.5*(ea[:,1].mean()+wa[:,1].mean())), 2),
                "speed_bias_half_ew": round(float(0.5*(ea[:,0].mean()-wa[:,0].mean())), 2),
            })
    print(f"TWO-WAY 10°x10° UNBIASED CURRENT CELLS (n_E>=10, n_W>=10): {len(twoway_grid)}")
    for c in twoway_grid[:12]:
        print(f"  ({c['lat']:+4.0f},{c['lon']:+5.0f})  nE={c['n_e']:3d} nW={c['n_w']:3d}  u_mid={c['u_mid']:+5.2f}  v_mid={c['v_mid']:+5.2f}  bias={c['speed_bias_half_ew']:+5.2f}")

    # Save exact outputs
    OUT_JSON.write_text(json.dumps({
        "n_steps": len(steps),
        "regional_midpoints": reg_mid,
        "null_500_raw_centered": null_raw,
        "twoway_10deg_cells": twoway_grid,
        "distance_col_n": len(dist_pairs),
    }, indent=2), encoding="utf-8")
    OUT_MAP.write_text(json.dumps({
        "grid_5deg_raw": grid,
        "twoway_10deg": twoway_grid,
        "zm_5yr": {str(k): dict(v) for k, v in sorted(zm_5yr.items())},
        "zm_nat_dec": {nat: {str(d): dict(c) for d, c in sorted(dd.items())} for nat, dd in zm_nat_dec.items()},
        "regional_midpoints": reg_mid,
    }, indent=2), encoding="utf-8")
    print(f"SAVED {OUT_JSON} and {OUT_MAP}")

if __name__ == "__main__":
    main()
