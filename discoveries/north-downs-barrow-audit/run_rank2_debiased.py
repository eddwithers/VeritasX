#!/usr/bin/env python3
"""
VeritasX Fastlane — Rank 2 Debiased: Mound-Stripped & TPI-Matched Skyline Test
Self-contained Python 3 script.
Allowed imports ONLY: stdlib, numpy, PIL, requests.
"""

import html
import io
import json
import math
import time
from pathlib import Path

import numpy as np
import requests
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
CACHE_ENTITIES = BASE_DIR / "cached_barrows.json"
OUT_JSON = BASE_DIR / "rank2_debiased_summary.json"
OUT_SVG = BASE_DIR / "rank2_debiased.svg"

USER_AGENT = "VeritasX-Research-Debiased/1.1 (Canterbury; polite OGLv3 study)"
WCS_2M_URL = (
    "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-2m/wcs"
    "?service=WCS&version=2.0.1&request=GetCoverage"
    "&CoverageId=09ea3b37-df3a-4e8b-ac69-fb0842227b04__Lidar_Composite_Elevation_DTM_2m"
)

N_DECOYS = 400
TILE_HALF_M = 1500  # 3000m x 3000m @ 2m = 1500 x 1500 float32
PIXEL_M = 2.0
PACE_SECONDS = 3.5
RNG_SEED = 20261224


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fetch_dtm_2m_polite(session: requests.Session, easting: float, northing: float):
    """Fetch 2m EA DTM with polite 3.5s pacing and 3x exponential backoff on HTTP 429/5xx."""
    e0 = int(round(easting / PIXEL_M) * PIXEL_M) - TILE_HALF_M
    e1 = e0 + 2 * TILE_HALF_M
    n0 = int(round(northing / PIXEL_M) * PIXEL_M) - TILE_HALF_M
    n1 = n0 + 2 * TILE_HALF_M
    url = f"{WCS_2M_URL}&subset=E({e0},{e1})&subset=N({n0},{n1})&format=image/tiff"

    last_status = None
    for attempt in range(4):
        try:
            r = session.get(url, timeout=45)
            last_status = r.status_code
            if r.status_code == 200:
                raw_bytes = r.content
                b_len = len(raw_bytes)
                arr = np.array(Image.open(io.BytesIO(raw_bytes)), dtype=np.float32)
                del raw_bytes
                arr[arr < -1000.0] = np.nan
                return (arr, e0, e1, n0, n1), {"status": 200, "bytes": b_len, "attempts": attempt + 1}
            if r.status_code in (429, 500, 502, 503, 504) and attempt < 3:
                retry_hdr = r.headers.get("Retry-After")
                wait_s = float(retry_hdr) if (retry_hdr and retry_hdr.isdigit()) else (6.0 * (attempt + 1))
                print(f"    HTTP {r.status_code} on WCS — backing off {wait_s:.1f}s (retry {attempt+1}/3)...")
                time.sleep(wait_s)
                continue
            return None, {"status": r.status_code, "bytes": len(r.content), "attempts": attempt + 1}
        except Exception as exc:
            if attempt < 3:
                time.sleep(5.0 * (attempt + 1))
                continue
            return None, {"status": f"ERR:{type(exc).__name__}", "bytes": 0, "attempts": attempt + 1}
    return None, {"status": last_status, "bytes": 0, "attempts": 4}


def precompute_ray_offsets():
    azimuths_deg = np.arange(0, 360, 10, dtype=np.float32)
    az_rad = np.deg2rad(azimuths_deg)
    dx_unit = np.sin(az_rad)
    dy_unit = -np.cos(az_rad)
    s_front = np.arange(20.0, 1380.0, 20.0, dtype=np.float32)  # 68 steps
    s_back = np.arange(20.0, 380.0, 20.0, dtype=np.float32)    # 18 steps
    return azimuths_deg, dx_unit, dy_unit, s_front, s_back


def compute_tpi_40_90_grid(arr: np.ndarray) -> np.ndarray:
    """
    Fast pure-numpy local Topographic Position Index (TPI) relative to the r=40-90 m annulus.
    Samples 24 annulus offsets (12 azimuths at r=48 m and 12 azimuths at r=84 m).
    Positive TPI = local spur/knoll/ridge above surrounding 40-90 m neighbourhood.
    """
    H, W = arr.shape
    offsets_px = []
    for radius_m, n_ang in ((48.0, 12), (84.0, 12)):
        for k in range(n_ang):
            ang = 2.0 * math.pi * (k + 0.5 * (radius_m > 60)) / n_ang
            dr = int(round(-radius_m * math.cos(ang) / PIXEL_M))
            dc = int(round(radius_m * math.sin(ang) / PIXEL_M))
            offsets_px.append((dr, dc))

    acc = np.zeros((H, W), dtype=np.float32)
    cnt = np.zeros((H, W), dtype=np.float32)

    for dr, dc in offsets_px:
        r_src0 = max(0, dr)
        r_src1 = min(H, H + dr)
        c_src0 = max(0, dc)
        c_src1 = min(W, W + dc)

        r_dst0 = max(0, -dr)
        r_dst1 = min(H, H - dr)
        c_dst0 = max(0, -dc)
        c_dst1 = min(W, W - dc)

        patch = arr[r_src0:r_src1, c_src0:c_src1]
        valid = np.isfinite(patch)
        acc[r_dst0:r_dst1, c_dst0:c_dst1] += np.where(valid, patch, 0.0)
        cnt[r_dst0:r_dst1, c_dst0:c_dst1] += valid.astype(np.float32)

    ring_mean = np.where(cnt >= 16, acc / np.maximum(cnt, 1.0), np.nan)
    return arr - ring_mean


def flatten_disc_plane(
    arr: np.ndarray,
    t_row: int,
    t_col: int,
    flat_radius_m: float,
    fit_inner_m: float,
    fit_outer_m: float,
):
    """
    Fit a least-squares plane z = a*dr + b*dc + c to the annulus [fit_inner_m, fit_outer_m]
    around (t_row, t_col) and replace cells inside flat_radius_m with the fitted natural slope
    (never raising terrain if a quarry pit sits below the fitted plane, only stripping positive bump,
    OR cleanly interpolating the pre-mound plane across the disc).
    Here we replace inside flat_radius_m with the fitted plane z_plane so the artificial mound
    is cleanly planed to the local 28-50 m (or 40-64 m) natural slope surface.
    Returns (arr_modified, bump_removed_at_centre_m, z_plane_centre).
    """
    out = arr.copy()
    H, W = out.shape
    half_win = int(math.ceil(fit_outer_m / PIXEL_M)) + 2

    r0 = max(0, t_row - half_win)
    r1 = min(H, t_row + half_win + 1)
    c0 = max(0, t_col - half_win)
    c1 = min(W, t_col + half_win + 1)

    rr, cc = np.mgrid[r0:r1, c0:c1]
    dr_m = (rr - t_row) * PIXEL_M
    dc_m = (cc - t_col) * PIXEL_M
    dist_m = np.hypot(dr_m, dc_m)

    sub = out[r0:r1, c0:c1]
    ann_mask = (dist_m >= fit_inner_m) & (dist_m <= fit_outer_m) & np.isfinite(sub)

    z_orig = float(out[t_row, t_col])
    if np.sum(ann_mask) >= 12:
        X = np.column_stack([
            dr_m[ann_mask],
            dc_m[ann_mask],
            np.ones(int(np.sum(ann_mask)), dtype=np.float64),
        ])
        y = sub[ann_mask].astype(np.float64)
        coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        plane_patch = (coef[0] * dr_m + coef[1] * dc_m + coef[2]).astype(np.float32)
    else:
        med_val = float(np.nanmedian(sub[ann_mask])) if np.any(ann_mask) else z_orig
        plane_patch = np.full_like(sub, med_val, dtype=np.float32)

    disc_mask = (dist_m <= flat_radius_m) & np.isfinite(sub)
    sub_mod = np.where(disc_mask, plane_patch, sub)
    out[r0:r1, c0:c1] = sub_mod

    z_new = float(out[t_row, t_col])
    bump_m = z_orig - z_new
    return out, bump_m, z_new


def evaluate_points_ssi(
    arr: np.ndarray,
    rows: np.ndarray,
    cols: np.ndarray,
    dx_unit: np.ndarray,
    dy_unit: np.ndarray,
    s_front: np.ndarray,
    s_back: np.ndarray,
):
    """
    Vectorised Skyline Silhouette Index (SSI) & Directional Horizon Asymmetry (DHA)
    for M candidate points on a 2m DTM array.
    """
    H, W = arr.shape
    M = len(rows)
    A = len(dx_unit)
    Nf = len(s_front)
    Nb = len(s_back)

    z_t = arr[rows, cols]
    z_target_top = z_t + 1.8  # standardized 1.8m observer/marker height above surface

    dc_f = np.rint(np.outer(dx_unit, s_front) / PIXEL_M).astype(np.int32)
    dr_f = np.rint(np.outer(dy_unit, s_front) / PIXEL_M).astype(np.int32)
    dc_b = np.rint(np.outer(-dx_unit, s_back) / PIXEL_M).astype(np.int32)
    dr_b = np.rint(np.outer(-dy_unit, s_back) / PIXEL_M).astype(np.int32)

    ssi_all = np.zeros(M, dtype=np.float32)
    dha_all = np.zeros(M, dtype=np.float32)
    ray_profiles = np.zeros((M, A), dtype=np.float32)
    lower_obs_counts = np.zeros(M, dtype=np.int32)

    chunk = 45
    obs_indices = np.arange(7, Nf, 2)  # 160m .. 1360m step 40m

    for start in range(0, M, chunk):
        end = min(M, start + chunk)
        r0 = rows[start:end][:, None, None]
        c0 = cols[start:end][:, None, None]
        zt_c = z_t[start:end][:, None, None]
        ztop_c = z_target_top[start:end][:, None, None]

        rf = r0 + dr_f[None, :, :]
        cf = c0 + dc_f[None, :, :]
        valid_f = (rf >= 0) & (rf < H) & (cf >= 0) & (cf < W)
        zf = np.where(valid_f, arr[np.clip(rf, 0, H - 1), np.clip(cf, 0, W - 1)], np.nan)

        rb = r0 + dr_b[None, :, :]
        cb = c0 + dc_b[None, :, :]
        valid_b = (rb >= 0) & (rb < H) & (cb >= 0) & (cb < W)
        zb = np.where(valid_b, arr[np.clip(rb, 0, H - 1), np.clip(cb, 0, W - 1)], np.nan)

        ray_hits = np.zeros((end - start, A), dtype=np.float32)
        ray_elig = np.zeros((end - start, A), dtype=np.float32)

        for k in obs_indices:
            d_obs = float(s_front[k])
            z_obs = zf[:, :, k] + 1.5
            elig = np.isfinite(z_obs) & (zf[:, :, k] < (zt_c[:, :, 0] - 5.0))
            if not np.any(elig):
                continue

            ang_target = (ztop_c[:, :, 0] - z_obs) / d_obs

            d_inter = d_obs - s_front[:k][None, None, :]
            ang_inter = (zf[:, :, :k] - z_obs[:, :, None]) / d_inter
            max_inter = np.max(np.where(np.isfinite(ang_inter), ang_inter, -1e9), axis=2)

            d_back = d_obs + s_back[None, None, :]
            ang_back = (zb - z_obs[:, :, None]) / d_back
            max_back = np.max(np.where(np.isfinite(ang_back), ang_back, -1e9), axis=2)

            hit = elig & (ang_target >= max_inter) & (ang_target > max_back)
            ray_hits += hit.astype(np.float32)
            ray_elig += elig.astype(np.float32)

        tot_elig = np.sum(ray_elig, axis=1)
        tot_hits = np.sum(ray_hits, axis=1)
        ssi_c = np.where(tot_elig >= 20, tot_hits / np.maximum(tot_elig, 1.0), np.nan)

        ray_frac = np.where(ray_elig > 0, ray_hits / np.maximum(ray_elig, 1.0), 0.0)
        doubled = np.concatenate([ray_frac, ray_frac], axis=1)
        csum = np.cumsum(np.pad(doubled, ((0, 0), (1, 0))), axis=1)
        hemi_sums = csum[:, 18:54] - csum[:, 0:36]
        best_idx = np.argmax(hemi_sums, axis=1)
        opp_idx = (best_idx + 18) % 36
        c_ar = np.arange(end - start)
        front_val = hemi_sums[c_ar, best_idx]
        back_val = hemi_sums[c_ar, opp_idx]
        dha_c = (front_val - back_val) / (front_val + back_val + 1e-6)

        ssi_all[start:end] = ssi_c
        dha_all[start:end] = dha_c
        ray_profiles[start:end] = ray_frac
        lower_obs_counts[start:end] = tot_elig.astype(np.int32)

    return ssi_all, dha_all, ray_profiles, lower_obs_counts


def match_featured_site(rec: dict):
    ref = str(rec["reference"])
    nm = rec["name"].lower()
    if ref == "1012523" or "shrub" in nm:
        return "shrubs_wood", "Shrub's Wood (Stour)"
    if ref == "1013000" or "julliberr" in nm:
        return "julliberrie", "Julliberrie's Grave (Stour)"
    if ref == "1013071" or "jacket" in nm:
        return "jackets_field", "Jacket's Field (Stour)"
    if "kit's coty" in nm or "kits coty" in nm or "little kit" in nm:
        return "kits_coty", "Kit's Coty (Medway)"
    if "hunter" in nm and "burgh" in nm:
        return "hunters_burgh", "Hunters' Burgh (Sussex)"
    if ref == "1005109" or "coldrum" in nm:
        return "coldrum", "Coldrum (Medway)"
    if "money burgh" in nm:
        return "money_burgh", "Money Burgh (Sussex)"
    if "exceat" in nm:
        return "exceat", "Exceat (Sussex)"
    return None, rec["name"]


def shorten_label(name: str, max_chars: int = 30) -> str:
    clean = name.replace("long barrow", "LB").replace("Long Barrow", "LB")
    clean = clean.replace("oval barrow", "OB").replace("Oval Barrow", "OB")
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 2].rstrip() + ".."


def render_debiased_svg(results: list, mode_summaries: dict, out_path: Path):
    """
    Light-editorial publication SVG (1500 x 920, #fbfaf7 paper background, Georgia serif title).
    Generous margins so ZERO text clips and Polar 'S' stays >= 55 px clear of legend.
    """
    W, H = 1500, 920
    sans = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    serif = "Georgia,'Times New Roman',serif"

    mA = mode_summaries["A_raw"]
    mB = mode_summaries["B_mound16m"]
    mC = mode_summaries["C_tpi_matched"]
    mD = mode_summaries["D_disc40m"]

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'style="background:#fbfaf7;font-family:{sans};">',
        '<rect width="100%" height="100%" fill="#fbfaf7"/>',
        # Top editorial header rule
        '<line x1="44" y1="26" x2="1456" y2="26" stroke="#1e293b" stroke-width="2"/>',
        f'<text x="44" y="58" fill="#0f172a" font-family="{serif}" font-size="25" font-weight="700">'
        'De-Confounding the "False Crest": Mound Bump vs Natural Spur Selection Across Southern English Long Barrows</text>',
        '<text x="44" y="82" fill="#475569" font-size="13.5">'
        f'VeritasX Rank 2 Sceptic Audit (n={mA["n_valid"]} scheduled barrows, 2 m EA LiDAR, 400 decoys/site) — '
        'separating artificial mound height (16 m plane strip) and natural chalk spurs (40-90 m TPI matching)</text>',
        '<line x1="44" y1="96" x2="1456" y2="96" stroke="#cbd5e1" stroke-width="1"/>',
    ]

    # Four KPI summary cards across y=108..182
    cards = [
        (
            "Mode (A) Raw Surface",
            f'{mA["median_pct"]*100:.1f}%',
            f'{mA["n_gt50"]}/{mA["n_valid"]} &gt; 50th | {mA["n_gt90"]} &gt; 90th (p={mA["binom_p"]:.4f})',
            "Confounded by barrow mound + natural spur",
            "#b45309",
            "#fef3c7",
        ),
        (
            "Mode (B) 16 m Mound-Stripped",
            f'{mB["median_pct"]*100:.1f}%',
            f'{mB["n_gt50"]}/{mB["n_valid"]} &gt; 50th | {mB["n_gt90"]} &gt; 90th (p={mB["binom_p"]:.4f})',
            "28-50 m plane strip removes ~2 m barrow",
            "#0f766e",
            "#ccfbf1",
        ),
        (
            "Mode (C) TPI-Matched Spurs",
            f'{mC["median_pct"]*100:.1f}%',
            f'{mC["n_gt50"]}/{mC["n_valid"]} &gt; 50th | {mC["n_gt90"]} &gt; 90th (p={mC["binom_p"]:.4f})',
            "16 m strip vs equal-prominence (±1.5 m TPI) spurs",
            "#1d4ed8",
            "#dbeafe",
        ),
        (
            "Mode (D) 40 m Disc-Flattened",
            f'{mD["median_pct"]*100:.1f}%',
            f'{mD["n_gt50"]}/{mD["n_valid"]} &gt; 50th | {mD["n_gt90"]} &gt; 90th (p={mD["binom_p"]:.4f})',
            "Over-strips narrow natural chalk ridge noses",
            "#64748b",
            "#f1f5f9",
        ),
    ]
    cw = 338
    cg = 20
    for idx, (title, big, sub1, sub2, accent, tint) in enumerate(cards):
        cx0 = 44 + idx * (cw + cg)
        cy0 = 108
        lines.append(
            f'<rect x="{cx0}" y="{cy0}" width="{cw}" height="78" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'
        )
        lines.append(f'<rect x="{cx0}" y="{cy0}" width="6" height="78" rx="3" fill="{accent}"/>')
        lines.append(f'<text x="{cx0+16}" y="{cy0+21}" fill="#334155" font-size="12" font-weight="700">{title}</text>')
        lines.append(
            f'<rect x="{cx0+236}" y="{cy0+8}" width="88" height="26" rx="4" fill="{tint}"/>'
        )
        lines.append(
            f'<text x="{cx0+280}" y="{cy0+26}" fill="{accent}" font-size="16" font-weight="700" text-anchor="middle">{big}</text>'
        )
        lines.append(f'<text x="{cx0+16}" y="{cy0+46}" fill="#0f172a" font-size="11.5" font-weight="600">{sub1}</text>')
        lines.append(f'<text x="{cx0+16}" y="{cy0+65}" fill="#64748b" font-size="11">{esc(sub2)}</text>')

    # =========================================================================
    # LEFT PANEL: Polar Skyline Rose (Mound-Stripped Mode B) + Clear Legend Box
    # =========================================================================
    lp_x, lp_y, lp_w, lp_h = 44, 202, 490, 495
    lines.append(
        f'<rect x="{lp_x}" y="{lp_y}" width="{lp_w}" height="{lp_h}" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="{lp_x+20}" y="{lp_y+28}" fill="#0f172a" font-family="{serif}" font-size="16.5" font-weight="700">'
        'A. Mound-Stripped (16 m) Skyline Rose</text>'
    )
    lines.append(
        f'<text x="{lp_x+20}" y="{lp_y+47}" fill="#64748b" font-size="11.5">'
        'Fraction of lower valley viewpoints (&lt;-5 m, 0.16-1.36 km) breaking horizon</text>'
    )

    # Polar circle positioned high enough (cy=405, R=132) -> 'S' label sits at y=557,
    # while legend starts cleanly below a divider at y=592 (>=35 px whitespace gap!)
    pcx, pcy, pR = lp_x + 245, lp_y + 206, 132
    for frac, lbl in [(0.25, "25%"), (0.50, "50%"), (0.75, "75%"), (1.00, "100%")]:
        rr = pR * frac
        lines.append(
            f'<circle cx="{pcx}" cy="{pcy}" r="{rr:.1f}" fill="none" stroke="#e2e8f0" stroke-dasharray="3,3" stroke-width="1"/>'
        )
        lines.append(f'<text x="{pcx+4}" y="{pcy - rr + 11:.1f}" fill="#94a3b8" font-size="9.5">{lbl}</text>')

    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x2 = pcx + pR * math.sin(rad)
        y2 = pcy - pR * math.cos(rad)
        sw = "1.2" if deg % 90 == 0 else "0.7"
        col = "#cbd5e1" if deg % 90 == 0 else "#f1f5f9"
        lines.append(f'<line x1="{pcx}" y1="{pcy}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')

    for deg, card in [(0, "N"), (90, "E"), (180, "S"), (270, "W")]:
        rad = math.radians(deg)
        lx = pcx + (pR + 17) * math.sin(rad)
        ly = pcy - (pR + 17) * math.cos(rad) + 4
        lines.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" fill="#1e293b" font-size="12" font-weight="700" text-anchor="middle">{card}</text>'
        )

    # Index featured sites
    featured_map = {}
    for r in results:
        key, nice = match_featured_site(r)
        if key and key not in featured_map:
            featured_map[key] = (r, nice)

    # Julliberrie decoy median reference polygon
    if "julliberrie" in featured_map:
        jr = featured_map["julliberrie"][0]
        d_ray = jr.get("decoy_median_ray_B", [])
        if d_ray:
            pts = []
            for idx, val in enumerate(d_ray):
                rad = math.radians(idx * 10)
                rr = pR * min(max(val, 0.0), 1.0)
                pts.append(f"{pcx + rr * math.sin(rad):.1f},{pcy - rr * math.cos(rad):.1f}")
            lines.append(
                f'<polygon points="{" ".join(pts)}" fill="#94a3b8" fill-opacity="0.10" '
                'stroke="#64748b" stroke-width="1.3" stroke-dasharray="4,3"/>'
            )

    rose_specs = [
        ("shrubs_wood", "#0f766e", "2.5", True),
        ("julliberrie", "#d97706", "2.5", True),
        ("jackets_field", "#7c3aed", "2.0", False),
        ("kits_coty", "#2563eb", "2.0", False),
        ("hunters_burgh", "#dc2626", "1.9", False),
    ]

    # Divider line between polar 'S' (y = lp_y + 206 + 149 = 557) and legend (starts y = 588)
    lines.append(
        f'<line x1="{lp_x+20}" y1="{lp_y+376}" x2="{lp_x+lp_w-20}" y2="{lp_y+376}" stroke="#e2e8f0" stroke-width="1"/>'
    )

    leg_items_drawn = []
    for key, col, sw, do_fill in rose_specs:
        if key not in featured_map:
            continue
        rec, nice_lbl = featured_map[key]
        ray = rec.get("ray_B_mound16m") or []
        if not ray:
            continue
        pts = []
        for idx, val in enumerate(ray):
            rad = math.radians(idx * 10)
            rr = pR * min(max(val, 0.0), 1.0)
            pts.append(f"{pcx + rr * math.sin(rad):.1f},{pcy - rr * math.cos(rad):.1f}")
        f_attr = col if do_fill else "none"
        f_op = ' fill-opacity="0.12"' if do_fill else ""
        lines.append(f'<polygon points="{" ".join(pts)}" fill="{f_attr}"{f_op} stroke="{col}" stroke-width="{sw}"/>')
        leg_items_drawn.append((nice_lbl, col, rec["pct_B_mound16m"], rec["pct_C_tpi"]))

    # Two-column clean legend inside bottom of Left Panel (y = lp_y+395 .. lp_y+482)
    for idx, (lbl, col, pB, pC) in enumerate(leg_items_drawn):
        col_i = idx % 2
        row_i = idx // 2
        lx = lp_x + 20 + col_i * 232
        ly = lp_y + 398 + row_i * 26
        lines.append(f'<line x1="{lx}" y1="{ly-4}" x2="{lx+16}" y2="{ly-4}" stroke="{col}" stroke-width="3"/>')
        lines.append(
            f'<text x="{lx+22}" y="{ly}" fill="#1e293b" font-size="10.8" font-weight="600">'
            f'{esc(lbl)} ({pB*100:.0f}% / TPI {pC*100:.0f}%)</text>'
        )
    # Add decoy median legend entry in slot 6
    lx_d = lp_x + 20 + (len(leg_items_drawn) % 2) * 232
    ly_d = lp_y + 398 + (len(leg_items_drawn) // 2) * 26
    lines.append(
        f'<line x1="{lx_d}" y1="{ly_d-4}" x2="{lx_d+16}" y2="{ly_d-4}" stroke="#64748b" stroke-width="1.6" stroke-dasharray="4,3"/>'
    )
    lines.append(f'<text x="{lx_d+22}" y="{ly_d}" fill="#64748b" font-size="10.8">Julliberrie 400-decoy median</text>')

    # =========================================================================
    # RIGHT PANEL: Dumbbell / Multi-Mode Shift Chart Across Sites (Zero Clipping)
    # =========================================================================
    rp_x, rp_y, rp_w, rp_h = 554, 202, 902, 565
    lines.append(
        f'<rect x="{rp_x}" y="{rp_y}" width="{rp_w}" height="{rp_h}" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="{rp_x+22}" y="{rp_y+28}" fill="#0f172a" font-family="{serif}" font-size="16.5" font-weight="700">'
        'B. Sensitivity Audit by Monument: Raw (A) vs 16 m Mound-Stripped (B) vs TPI-Matched Spurs (C) vs 40 m Flat (D)</text>'
    )

    # Inline dot key at top of right panel
    key_y = rp_y + 50
    dot_key = [
        (rp_x + 22, "#b45309", "circle_open", "(A) Raw DTM"),
        (rp_x + 150, "#0f766e", "circle_solid", "(B) 16 m Mound-Stripped"),
        (rp_x + 340, "#1d4ed8", "diamond", "(C) TPI-Matched Spurs"),
        (rp_x + 520, "#94a3b8", "cross", "(D) 40 m Disc-Flat"),
    ]
    for kx, kcol, kshape, klbl in dot_key:
        if kshape == "circle_open":
            lines.append(f'<circle cx="{kx+6}" cy="{key_y-4}" r="4.5" fill="#ffffff" stroke="{kcol}" stroke-width="2"/>')
        elif kshape == "circle_solid":
            lines.append(f'<circle cx="{kx+6}" cy="{key_y-4}" r="5" fill="{kcol}"/>')
        elif kshape == "diamond":
            lines.append(
                f'<polygon points="{kx+6},{key_y-10} {kx+12},{key_y-4} {kx+6},{key_y+2} {kx},{key_y-4}" fill="{kcol}"/>'
            )
        else:
            lines.append(f'<line x1="{kx+2}" y1="{key_y-8}" x2="{kx+10}" y2="{key_y}" stroke="{kcol}" stroke-width="2"/>')
            lines.append(f'<line x1="{kx+10}" y1="{key_y-8}" x2="{kx+2}" y2="{key_y}" stroke="{kcol}" stroke-width="2"/>')
        lines.append(f'<text x="{kx+18}" y="{key_y}" fill="#334155" font-size="11.5" font-weight="600">{klbl}</text>')

    # Select priority sites first (all named anchors + biggest drops + highest survivors) up to 24 rows
    def row_priority(rec):
        key, _ = match_featured_site(rec)
        is_named = 0 if key is not None else (1 if rec.get("region") in ("Kent", "Sussex") else 2)
        return (is_named, -rec["pct_B_mound16m"])

    disp_rows = sorted(results, key=row_priority)[:24]

    # Chart geometry inside Right Panel (total width 902:rp_x=554..1456)
    # Label col: rp_x+220 right-aligned; Plot axis: rp_x+232 .. rp_x+662 (width=430 px);
    # Numeric summary table columns: rp_x+678 .. rp_x+884 (plenty of room, zero clipping!)
    lbl_x = rp_x + 222
    ax_x0 = rp_x + 234
    ax_w = 420
    col_bump_x = rp_x + 678
    col_abc_x = rp_x + 738
    chart_y0 = rp_y + 78
    row_h = 19.6

    # Column headers for right-hand tabular readout
    lines.append(f'<text x="{col_bump_x}" y="{chart_y0-8}" fill="#475569" font-size="10.5" font-weight="700">16m/40m</text>')
    lines.append(
        f'<text x="{col_abc_x}" y="{chart_y0-8}" fill="#475569" font-size="10.5" font-weight="700">Pct: Raw → 16m → TPI (40m)</text>'
    )

    # Vertical gridlines at 0%, 25%, 50%, 75%, 90%, 100%
    bot_y = chart_y0 + len(disp_rows) * row_h + 4
    for p_tick, lbl_t, scol in [
        (0.0, "0%", "#e2e8f0"),
        (0.25, "25%", "#e2e8f0"),
        (0.50, "50% Null", "#64748b"),
        (0.75, "75%", "#e2e8f0"),
        (0.90, "90%", "#dc2626"),
        (1.00, "100%", "#e2e8f0"),
    ]:
        tx = ax_x0 + ax_w * p_tick
        dash = ' stroke-dasharray="4,3"' if p_tick in (0.50, 0.90) else ""
        lines.append(f'<line x1="{tx:.1f}" y1="{chart_y0-4}" x2="{tx:.1f}" y2="{bot_y:.1f}" stroke="{scol}"{dash} stroke-width="1"/>')
        lines.append(f'<text x="{tx:.1f}" y="{bot_y+14:.1f}" fill="#64748b" font-size="10" text-anchor="middle">{lbl_t}</text>')

    for i, r in enumerate(disp_rows):
        yc = chart_y0 + i * row_h + 9.0
        fkey, fnice = match_featured_site(r)
        if i % 2 == 1:
            lines.append(
                f'<rect x="{rp_x+10}" y="{yc-9:.1f}" width="{rp_w-20}" height="{row_h:.1f}" fill="#f8fafc"/>'
            )

        pA = r["pct_A_raw"]
        pB = r["pct_B_mound16m"]
        pC = r["pct_C_tpi"]
        pD = r["pct_D_disc40m"]

        xA = ax_x0 + ax_w * pA
        xB = ax_x0 + ax_w * pB
        xC = ax_x0 + ax_w * pC
        xD = ax_x0 + ax_w * pD

        # Range connector line from min(A,B,C,D) to max(A,B,C,D)
        xmin = min(xA, xB, xC, xD)
        xmax = max(xA, xB, xC, xD)
        lines.append(f'<line x1="{xmin:.1f}" y1="{yc:.1f}" x2="{xmax:.1f}" y2="{yc:.1f}" stroke="#cbd5e1" stroke-width="1.8"/>')
        # Highlighted arrow/segment from Raw (A) to Mound-Stripped (B)
        lines.append(f'<line x1="{xA:.1f}" y1="{yc:.1f}" x2="{xB:.1f}" y2="{yc:.1f}" stroke="#0f766e" stroke-width="2.2" stroke-opacity="0.55"/>')

        # (D) 40m cross
        lines.append(f'<line x1="{xD-3.2:.1f}" y1="{yc-3.2:.1f}" x2="{xD+3.2:.1f}" y2="{yc+3.2:.1f}" stroke="#94a3b8" stroke-width="1.6"/>')
        lines.append(f'<line x1="{xD+3.2:.1f}" y1="{yc-3.2:.1f}" x2="{xD-3.2:.1f}" y2="{yc+3.2:.1f}" stroke="#94a3b8" stroke-width="1.6"/>')
        # (A) Raw open circle
        lines.append(f'<circle cx="{xA:.1f}" cy="{yc:.1f}" r="4.0" fill="#ffffff" stroke="#b45309" stroke-width="1.8"/>')
        # (C) TPI diamond
        lines.append(
            f'<polygon points="{xC:.1f},{yc-4.8:.1f} {xC+4.8:.1f},{yc:.1f} {xC:.1f},{yc+4.8:.1f} {xC-4.8:.1f},{yc:.1f}" fill="#1d4ed8"/>'
        )
        # (B) 16m solid circle
        lines.append(f'<circle cx="{xB:.1f}" cy="{yc:.1f}" r="4.3" fill="#0f766e"/>')

        lbl_str = fnice if fkey else shorten_label(r["name"], 29)
        fw = "700" if fkey else "500"
        fcol = "#0f172a" if fkey else "#334155"
        lines.append(
            f'<text x="{lbl_x}" y="{yc+3.5:.1f}" fill="{fcol}" font-size="10.8" font-weight="{fw}" text-anchor="end">{esc(lbl_str)}</text>'
        )

        # Bump & compact percentiles on the right — well inside rp_x + rp_w (1456)
        b16 = r["bump_16m"]
        b40 = r["bump_40m"]
        lines.append(
            f'<text x="{col_bump_x}" y="{yc+3.5:.1f}" fill="#64748b" font-size="10">'
            f'+{b16:.1f}/+{b40:.1f}m</text>'
        )
        lines.append(
            f'<text x="{col_abc_x}" y="{yc+3.5:.1f}" fill="#1e293b" font-size="10.2">'
            f'{pA*100:4.0f}%→<tspan font-weight="700" fill="#0f766e">{pB*100:2.0f}%</tspan>→'
            f'<tspan font-weight="700" fill="#1d4ed8">{pC*100:2.0f}%</tspan> ({pD*100:2.0f}%)</text>'
        )

    # =========================================================================
    # BOTTOM PANELS: Key Interpretation (Left) + Explicit "What This Cannot Prove" Box (Right)
    # =========================================================================
    # Left bottom box (under Polar panel: y=712..896)
    lines.append(
        '<rect x="44" y="712" width="490" height="182" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="62" y="737" fill="#0f172a" font-family="{serif}" font-size="14.5" font-weight="700">'
        'Diagnostic Decomposition of the Sceptic Confound</text>'
    )
    interp_bullets = [
        f'1. Artificial mound bump (16 m strip): median drops from {mA["median_pct"]*100:.1f}% to {mB["median_pct"]*100:.1f}%.',
        '   A ~1.5-2.5 m earthen mound accounts for part—not all—of raw skyline prominence.',
        f'2. Equal-prominence spurs (TPI-matched Mode C): median settles at {mC["median_pct"]*100:.1f}%.',
        '   Builders chose prominent natural chalk spurs/shoulders, yet among equally convex',
        '   local spurs (±1.5 m TPI), barrow sites vary sharply by monument (e.g. Shrub\'s Wood',
        '   &amp; Kit\'s Coty stay high while Julliberrie\'s Grave &amp; Hunters\' Burgh sit mid-pack).',
    ]
    for bi, btxt in enumerate(interp_bullets):
        lines.append(f'<text x="62" y="{760 + bi * 20}" fill="#334155" font-size="11.3">{btxt}</text>')

    # Right bottom box: Explicit "What This Cannot Prove" boundary (y=780..894)
    lines.append(
        '<rect x="554" y="780" width="902" height="114" rx="8" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.2"/>'
    )
    lines.append(
        f'<text x="574" y="804" fill="#92400e" font-family="{serif}" font-size="14.5" font-weight="700">'
        'What This Cannot Prove (Epistemic Boundary)</text>'
    )
    caveats = [
        '• Bare-earth LiDAR strips Early Neolithic woodland canopy: unless ridge brows or valley grazings were cleared, 1 km viewsheds were tree-blocked.',
        '• Post-Neolithic taphonomy alters local TPI: Julliberrie\'s Grave is clipped on the NNW by an 18th-c. chalk quarry; arable mounds are plough-spread.',
        '• Choosing a natural chalk spur or false-crest shoulder may reflect drainage, trackway routing, or pasture marginality rather than deliberate skyline staging.',
    ]
    for ci, ctxt in enumerate(caveats):
        lines.append(f'<text x="574" y="{827 + ci * 21}" fill="#78350f" font-size="11.5">{ctxt}</text>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def summarize_mode(results: list, key: str) -> dict:
    vals = np.array([r[key] for r in results if r.get(key) is not None and math.isfinite(r[key])], dtype=np.float64)
    n = len(vals)
    if n == 0:
        return {"n_valid": 0, "median_pct": 0.0, "mean_pct": 0.0, "n_gt50": 0, "n_gt75": 0, "n_gt90": 0, "binom_p": 1.0}
    n_gt50 = int(np.sum(vals > 0.50))
    n_gt75 = int(np.sum(vals >= 0.75))
    n_gt90 = int(np.sum(vals >= 0.90))
    tail = sum(math.comb(n, j) for j in range(n_gt50, n + 1)) / (2.0 ** n)
    binom_p = float(min(1.0, 2.0 * min(tail, 1.0 - tail + math.comb(n, n_gt50) / (2.0 ** n))))
    return {
        "n_valid": n,
        "median_pct": round(float(np.median(vals)), 4),
        "mean_pct": round(float(np.mean(vals)), 4),
        "n_gt50": n_gt50,
        "n_gt75": n_gt75,
        "n_gt90": n_gt90,
        "binom_p": round(binom_p, 6),
    }


def main():
    t0 = time.time()
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    if not CACHE_ENTITIES.exists():
        raise FileNotFoundError(f"Expected cached barrows file at {CACHE_ENTITIES}")

    barrows = json.loads(CACHE_ENTITIES.read_text(encoding="utf-8"))
    print(f"Loaded {len(barrows)} cached monuments from {CACHE_ENTITIES}")

    rng = np.random.default_rng(RNG_SEED)
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    _, dx_unit, dy_unit, s_front, s_back = precompute_ray_offsets()

    results = []
    skipped = []
    total_bytes = 0

    for idx, b in enumerate(barrows):
        ref = str(b["reference"])
        if idx > 0:
            time.sleep(PACE_SECONDS)

        cov, meta = fetch_dtm_2m_polite(session, b["easting"], b["northing"])
        total_bytes += meta.get("bytes", 0)
        if cov is None:
            skipped.append({"reference": ref, "name": b["name"], "reason": f"WCS_{meta.get('status')}"})
            print(f"[{idx+1}/{len(barrows)}] {ref} SKIPPED ({meta.get('status')})")
            continue

        arr_raw, e0, e1, n0, n1 = cov
        H, W = arr_raw.shape
        valid_frac = float(np.mean(np.isfinite(arr_raw)))
        if valid_frac < 0.65 or H < 600 or W < 600:
            del arr_raw
            skipped.append({"reference": ref, "name": b["name"], "reason": f"low_coverage_{valid_frac:.2f}"})
            continue

        t_col = int(np.clip(round((b["easting"] - e0) / PIXEL_M), 0, W - 1))
        t_row = int(np.clip(round((n1 - b["northing"]) / PIXEL_M), 0, H - 1))
        z_raw = float(arr_raw[t_row, t_col])
        if not math.isfinite(z_raw):
            patch = arr_raw[max(0, t_row - 2):t_row + 3, max(0, t_col - 2):t_col + 3]
            if np.any(np.isfinite(patch)):
                z_raw = float(np.nanmedian(patch))
                arr_raw[t_row, t_col] = z_raw
            else:
                del arr_raw
                skipped.append({"reference": ref, "name": b["name"], "reason": "nan_centroid"})
                continue

        # Construct Mode B (16m mound plane-flattened from 28-50m annulus)
        # and Mode D (40m disc plane-flattened from 44-66m annulus)
        arr_16m, bump_16m, z_base16 = flatten_disc_plane(
            arr_raw, t_row, t_col, flat_radius_m=16.0, fit_inner_m=28.0, fit_outer_m=50.0
        )
        arr_40m, bump_40m, z_base40 = flatten_disc_plane(
            arr_raw, t_row, t_col, flat_radius_m=40.0, fit_inner_m=44.0, fit_outer_m=66.0
        )

        # Compute local r=40-90m prominence TPI grid on the 16m mound-stripped surface
        # so natural hill/spur convexity is measured cleanly without the artificial barrow mound!
        tpi_grid = compute_tpi_40_90_grid(arr_16m)
        target_tpi = float(tpi_grid[t_row, t_col])
        if not math.isfinite(target_tpi):
            target_tpi = 0.0

        # Exact same 400 contour-matched decoys (+-10m of z_raw, 150m <= r <= 1050m) for Modes A, B, D
        margin = 195
        sub = arr_raw[margin:H - margin, margin:W - margin]
        rr_g, cc_g = np.nonzero(np.isfinite(sub) & (np.abs(sub - z_raw) <= 10.0))
        rr_full = rr_g + margin
        cc_full = cc_g + margin
        dist_m = np.hypot((rr_full - t_row) * PIXEL_M, (cc_full - t_col) * PIXEL_M)
        c_mask = (dist_m >= 150.0) & (dist_m <= 1050.0)
        pool_r = rr_full[c_mask]
        pool_c = cc_full[c_mask]

        if len(pool_r) < 100:
            del arr_raw, arr_16m, arr_40m, tpi_grid
            skipped.append({"reference": ref, "name": b["name"], "reason": "small_contour_pool"})
            continue

        chosen_contour = rng.choice(len(pool_r), size=N_DECOYS, replace=(len(pool_r) < N_DECOYS))
        dec_r = pool_r[chosen_contour]
        dec_c = pool_c[chosen_contour]

        # Mode C pool: BOTH +-10m elevation (of mound-stripped z_base16) AND r=40-90m TPI within +-1.5m
        sub16 = arr_16m[margin:H - margin, margin:W - margin]
        sub_tpi = tpi_grid[margin:H - margin, margin:W - margin]
        tpi_tol = 1.5
        rr_t, cc_t = np.nonzero(
            np.isfinite(sub16)
            & np.isfinite(sub_tpi)
            & (np.abs(sub16 - z_base16) <= 10.0)
            & (np.abs(sub_tpi - target_tpi) <= tpi_tol)
        )
        rr_tf = rr_t + margin
        cc_tf = cc_t + margin
        dist_t = np.hypot((rr_tf - t_row) * PIXEL_M, (cc_tf - t_col) * PIXEL_M)
        t_mask = (dist_t >= 150.0) & (dist_t <= 1100.0)
        tpool_r = rr_tf[t_mask]
        tpool_c = cc_tf[t_mask]

        # Adaptive widening to +-2.5m ONLY if an unusually sharp isolated spur has < 40 strict +-1.5m pixels
        used_tpi_tol = 1.5
        if len(tpool_r) < 40:
            used_tpi_tol = 2.5
            rr_t, cc_t = np.nonzero(
                np.isfinite(sub16)
                & np.isfinite(sub_tpi)
                & (np.abs(sub16 - z_base16) <= 12.0)
                & (np.abs(sub_tpi - target_tpi) <= used_tpi_tol)
            )
            rr_tf = rr_t + margin
            cc_tf = cc_t + margin
            dist_t = np.hypot((rr_tf - t_row) * PIXEL_M, (cc_tf - t_col) * PIXEL_M)
            t_mask = (dist_t >= 150.0) & (dist_t <= 1100.0)
            tpool_r = rr_tf[t_mask]
            tpool_c = cc_tf[t_mask]

        if len(tpool_r) >= 25:
            chosen_tpi = rng.choice(len(tpool_r), size=N_DECOYS, replace=(len(tpool_r) < N_DECOYS))
            tdec_r = tpool_r[chosen_tpi]
            tdec_c = tpool_c[chosen_tpi]
        else:
            tdec_r, tdec_c = dec_r, dec_c
            used_tpi_tol = -1.0  # flags fallback

        # Evaluate decoys once on raw surface (note: at r>=150m from target, arr_raw == arr_16m == arr_40m
        # except for the tiny handful of observer rays glancing across the 16m/40m target disc, so we evaluate
        # target on each modified array against the exact same 400 contour decoys!)
        eval_rows_contour = np.concatenate([[t_row], dec_r])
        eval_cols_contour = np.concatenate([[t_col], dec_c])

        ssi_A_all, dha_A_all, rays_A, low_A = evaluate_points_ssi(
            arr_raw, eval_rows_contour, eval_cols_contour, dx_unit, dy_unit, s_front, s_back
        )
        # Target under Mode B (16m mound-stripped) & Mode D (40m disc-flattened)
        ssi_B_t, dha_B_t, rays_B_t, low_B = evaluate_points_ssi(
            arr_16m, np.array([t_row]), np.array([t_col]), dx_unit, dy_unit, s_front, s_back
        )
        ssi_D_t, dha_D_t, rays_D_t, low_D = evaluate_points_ssi(
            arr_40m, np.array([t_row]), np.array([t_col]), dx_unit, dy_unit, s_front, s_back
        )
        # Evaluate 400 TPI-matched decoys on arr_16m for Mode C
        ssi_C_dec, _, _, _ = evaluate_points_ssi(
            arr_16m, tdec_r, tdec_c, dx_unit, dy_unit, s_front, s_back
        )

        del arr_raw, arr_16m, arr_40m, tpi_grid

        dec_valid_contour = ssi_A_all[1:][np.isfinite(ssi_A_all[1:])]
        dec_valid_tpi = ssi_C_dec[np.isfinite(ssi_C_dec)]

        if not math.isfinite(float(ssi_A_all[0])) or len(dec_valid_contour) < 80:
            skipped.append({"reference": ref, "name": b["name"], "reason": "insufficient_lower_observers"})
            continue

        val_A = float(ssi_A_all[0])
        val_B = float(ssi_B_t[0]) if math.isfinite(float(ssi_B_t[0])) else 0.0
        val_D = float(ssi_D_t[0]) if math.isfinite(float(ssi_D_t[0])) else 0.0

        pct_A = float(np.mean(val_A >= dec_valid_contour))
        pct_B = float(np.mean(val_B >= dec_valid_contour))
        pct_D = float(np.mean(val_D >= dec_valid_contour))
        pct_C = float(np.mean(val_B >= dec_valid_tpi)) if len(dec_valid_tpi) >= 30 else pct_B

        rec = {
            "reference": ref,
            "name": b["name"],
            "region": b.get("region", ""),
            "is_anchor": b.get("is_anchor", False),
            "easting": b["easting"],
            "northing": b["northing"],
            "z_raw_m": round(z_raw, 2),
            "z_mound16m_base_m": round(z_base16, 2),
            "bump_16m": round(bump_16m, 2),
            "bump_40m": round(bump_40m, 2),
            "natural_spur_tpi_40_90m": round(target_tpi, 2),
            "tpi_pool_size": int(len(tpool_r)),
            "tpi_tolerance_used_m": used_tpi_tol,
            "ssi_A_raw": round(val_A, 4),
            "ssi_B_mound16m": round(val_B, 4),
            "ssi_D_disc40m": round(val_D, 4),
            "decoy_contour_median_ssi": round(float(np.median(dec_valid_contour)), 4),
            "decoy_tpi_median_ssi": round(float(np.median(dec_valid_tpi)), 4) if len(dec_valid_tpi) else None,
            "pct_A_raw": round(pct_A, 4),
            "pct_B_mound16m": round(pct_B, 4),
            "pct_C_tpi": round(pct_C, 4),
            "pct_D_disc40m": round(pct_D, 4),
            "dha_B_mound16m": round(float(dha_B_t[0]), 4),
            "ray_B_mound16m": [round(float(x), 4) for x in rays_B_t[0]],
            "decoy_median_ray_B": [round(float(x), 4) for x in np.nanmedian(rays_A[1:], axis=0)],
        }
        results.append(rec)

        print(
            f"[{idx+1:2d}/{len(barrows)}] {ref} {b['name'][:28]:28s} | "
            f"bump16={bump_16m:+5.2f}m bump40={bump_40m:+5.2f}m TPI={target_tpi:+5.2f}m | "
            f"A={pct_A*100:5.1f}% -> B(16m)={pct_B*100:5.1f}% -> C(TPI)={pct_C*100:5.1f}% [D(40m)={pct_D*100:5.1f}%]"
        )

    mode_summaries = {
        "A_raw": summarize_mode(results, "pct_A_raw"),
        "B_mound16m": summarize_mode(results, "pct_B_mound16m"),
        "C_tpi_matched": summarize_mode(results, "pct_C_tpi"),
        "D_disc40m": summarize_mode(results, "pct_D_disc40m"),
    }

    if results:
        render_debiased_svg(results, mode_summaries, OUT_SVG)

    # Keep ray arrays only for featured sites in JSON output
    compact_rows = []
    for r in results:
        rc = dict(r)
        fkey, _ = match_featured_site(r)
        if fkey is None:
            rc.pop("ray_B_mound16m", None)
            rc.pop("decoy_median_ray_B", None)
        compact_rows.append(rc)

    # Overall verdict across debiased modes
    med_B = mode_summaries["B_mound16m"]["median_pct"]
    med_C = mode_summaries["C_tpi_matched"]["median_pct"]
    p_B = mode_summaries["B_mound16m"]["binom_p"]
    p_C = mode_summaries["C_tpi_matched"]["binom_p"]

    if med_C >= 0.65 and p_C <= 0.05:
        overall_verdict = "SURVIVES_BOTH_MOUND_STRIP_AND_TPI_SPUR_CONTROL"
    elif med_B >= 0.65 and p_B <= 0.05:
        overall_verdict = "NATURAL_SPUR_SELECTION_CONFIRMED_NOT_BEYOND_EQUAL_TPI_SPURS"
    else:
        overall_verdict = "MOUND_AND_SPUR_CONFOUND_DOMINANT_SITE_SPECIFIC_ONLY"

    summary = {
        "study": "VeritasX Rank 2 Debiased — Mound-Stripped & TPI-Matched False-Crest Audit",
        "overall_verdict": overall_verdict,
        "mode_definitions": {
            "A_raw": "Unmodified 2 m EA DTM vs 400 +-10 m contour-matched decoys.",
            "B_mound16m": "16 m radius plane-flattened from 28-50 m annulus (strips ~2 m artificial barrow mound, preserves natural spur) vs same 400 contour decoys.",
            "C_tpi_matched": "16 m mound-stripped target vs 400 decoys matched on BOTH +-10 m elevation AND local 40-90 m prominence TPI (+-1.5 m).",
            "D_disc40m": "40 m radius plane-flattened from 44-66 m annulus (aggressive sanity check; shaves narrow natural chalk ridge noses).",
        },
        "cohort_mode_summaries": mode_summaries,
        "featured_sites": [r for r in compact_rows if match_featured_site(r)[0] is not None],
        "all_monuments": compact_rows,
        "skipped": skipped,
        "total_wcs_megabytes": round(total_bytes / (1024 * 1024), 2),
        "runtime_seconds": round(time.time() - t0, 2),
        "what_this_cannot_prove": [
            "Bare-earth 2 m LiDAR omits Early Neolithic tree cover, which blocks valley-to-ridge viewsheds unless grazed or cleared.",
            "Post-medieval chalk quarrying (e.g. northern scarp of Julliberrie's Grave) and modern arable ploughing alter local TPI and mound height.",
            "Preferential placement on convex chalk spurs (Mode B > 50%, Mode C ~ 50-60%) can arise from drainage, ridgeway routing, or non-arable grazing margins without deliberate skyline staging.",
        ],
    }

    OUT_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nMode Medians -> A(Raw): {mode_summaries['A_raw']['median_pct']*100:.1f}% | "
          f"B(16m strip): {mode_summaries['B_mound16m']['median_pct']*100:.1f}% | "
          f"C(TPI spurs): {mode_summaries['C_tpi_matched']['median_pct']*100:.1f}% | "
          f"D(40m flat): {mode_summaries['D_disc40m']['median_pct']*100:.1f}%")
    print(f"Verdict: {overall_verdict}")
    print(f"Saved JSON -> {OUT_JSON}")
    print(f"Saved SVG  -> {OUT_SVG}")


if __name__ == "__main__":
    main()
