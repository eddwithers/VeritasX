#!/usr/bin/env python3
"""
VeritasX Fastlane — Rank 3 Publication Figure Renderer
Reads rank3_summary.json, fetches (or uses cached) Ancient Woodland Inventory polygons
for the North Downs / Kent corridor, and writes a crisp light-editorial SVG:
rank3_survival_atlas.svg (1560 x 980).
Allowed imports ONLY: stdlib, numpy, PIL, requests.
"""

import html
import json
import math
import time
from pathlib import Path

import numpy as np
import requests

BASE_DIR = Path(__file__).resolve().parent
SUMMARY_PATH = BASE_DIR / "rank3_summary.json"
AWI_CACHE_PATH = BASE_DIR / "cached_awi_rings_osgb.json"
OUT_SVG = BASE_DIR / "rank3_survival_atlas.svg"

USER_AGENT = "VeritasX-Research-Atlas/1.1 (Canterbury; OGLv3 open-data study)"
AWI_QUERY_URL = (
    "https://services.arcgis.com/JJzESW51TqeY9uat/arcgis/rest/services/"
    "Ancient_Woodland_England/FeatureServer/0/query"
)

# WGS84 bbox requested (0.25, 51.07, 1.42, 51.42) & matching OSGB corridor frame
KENT_WGS84_BBOX = "0.25,51.07,1.42,51.42"
MAP_E0, MAP_E1 = 558000.0, 639000.0  # 81 km W-E
MAP_N0, MAP_N1 = 134000.0, 170000.0  # 36 km S-N


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def wgs84_to_osgb36(lon_deg: float, lat_deg: float):
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    a_wgs, b_wgs = 6378137.0, 6356752.3141
    e2_wgs = 1.0 - (b_wgs * b_wgs) / (a_wgs * a_wgs)
    sin_lat, cos_lat = math.sin(lat), math.cos(lat)
    nu = a_wgs / math.sqrt(1.0 - e2_wgs * sin_lat * sin_lat)
    x1 = nu * cos_lat * math.cos(lon)
    y1 = nu * cos_lat * math.sin(lon)
    z1 = (1.0 - e2_wgs) * nu * sin_lat

    tx, ty, tz = -446.448, 125.157, -542.060
    s = 20.4894e-6
    rx = math.radians(-0.1502 / 3600.0)
    ry = math.radians(-0.2470 / 3600.0)
    rz = math.radians(-0.8421 / 3600.0)
    x2 = tx + (1.0 + s) * x1 - rz * y1 + ry * z1
    y2 = ty + rz * x1 + (1.0 + s) * y1 - rx * z1
    z2 = tz - ry * x1 + rx * y1 + (1.0 + s) * z1

    a, b = 6377563.396, 6356256.909
    e2 = 1.0 - (b * b) / (a * a)
    p = math.sqrt(x2 * x2 + y2 * y2)
    phi = math.atan2(z2, p * (1.0 - e2))
    for _ in range(6):
        sp = math.sin(phi)
        nu_a = a / math.sqrt(1.0 - e2 * sp * sp)
        phi = math.atan2(z2 + e2 * nu_a * sp, p)
    lam = math.atan2(y2, x2)

    F0 = 0.9996012717
    phi0, lam0 = math.radians(49.0), math.radians(-2.0)
    N0, E0 = -100000.0, 400000.0
    n = (a - b) / (a + b)
    sin_phi, cos_phi, tan_phi = math.sin(phi), math.cos(phi), math.tan(phi)
    nu_p = a * F0 / math.sqrt(1.0 - e2 * sin_phi * sin_phi)
    rho = a * F0 * (1.0 - e2) / ((1.0 - e2 * sin_phi * sin_phi) ** 1.5)
    eta2 = nu_p / rho - 1.0
    dphi, sphi = phi - phi0, phi + phi0
    M = b * F0 * (
        (1.0 + n + 1.25 * n * n + 1.25 * n ** 3) * dphi
        - (3.0 * n + 3.0 * n * n + 2.625 * n ** 3) * math.sin(dphi) * math.cos(sphi)
        + (1.875 * n * n + 1.875 * n ** 3) * math.sin(2.0 * dphi) * math.cos(2.0 * sphi)
        - (35.0 / 24.0) * (n ** 3) * math.sin(3.0 * dphi) * math.cos(3.0 * sphi)
    )
    I = M + N0
    II = (nu_p / 2.0) * sin_phi * cos_phi
    III = (nu_p / 24.0) * sin_phi * (cos_phi ** 3) * (5.0 - tan_phi ** 2 + 9.0 * eta2)
    IIIA = (nu_p / 720.0) * sin_phi * (cos_phi ** 5) * (61.0 - 58.0 * tan_phi ** 2 + tan_phi ** 4)
    IV = nu_p * cos_phi
    V = (nu_p / 6.0) * (cos_phi ** 3) * (nu_p / rho - tan_phi ** 2)
    VI = (nu_p / 120.0) * (cos_phi ** 5) * (
        5.0 - 18.0 * tan_phi ** 2 + tan_phi ** 4 + 14.0 * eta2 - 58.0 * (tan_phi ** 2) * eta2
    )
    dlam = lam - lam0
    northing = I + II * (dlam ** 2) + III * (dlam ** 4) + IIIA * (dlam ** 6)
    easting = E0 + IV * dlam + V * (dlam ** 3) + VI * (dlam ** 5)
    return easting, northing


def decimate_ring_osgb(pts_osgb: list, min_step_m: float = 35.0) -> list:
    """
    Keep SVG crisp and compact (~2-4 MB instead of 40 MB) by dropping vertices closer
    than 35 m (~0.4 px at map scale) while preserving every polygon >= 4 vertices.
    """
    if len(pts_osgb) <= 6:
        return [[round(p[0], 0), round(p[1], 0)] for p in pts_osgb]
    out = [[round(pts_osgb[0][0], 0), round(pts_osgb[0][1], 0)]]
    last_e, last_n = pts_osgb[0][0], pts_osgb[0][1]
    min_d2 = min_step_m * min_step_m
    for e, n in pts_osgb[1:-1]:
        if (e - last_e) ** 2 + (n - last_n) ** 2 >= min_d2:
            out.append([round(e, 0), round(n, 0)])
            last_e, last_n = e, n
    if len(out) < 3:
        mid = pts_osgb[len(pts_osgb) // 2]
        out.append([round(mid[0], 0), round(mid[1], 0)])
        qtr = pts_osgb[len(pts_osgb) // 4]
        out.insert(1, [round(qtr[0], 0), round(qtr[1], 0)])
    return out


def fetch_awi_polygons(session: requests.Session):
    """
    Fetch Ancient Woodland polygons clipped to WGS84 bbox 0.25,51.07,1.42,51.42
    (requesting outSR=27700 with GeoJSON/EsriJSON fallback), caching simplified OSGB rings locally.
    """
    if AWI_CACHE_PATH.exists():
        try:
            cached = json.loads(AWI_CACHE_PATH.read_text(encoding="utf-8"))
            if cached.get("polygons") and len(cached["polygons"]) >= 500:
                print(f"Loaded {len(cached['polygons'])} cached AWI polygons from {AWI_CACHE_PATH}")
                return cached["polygons"], cached.get("raw_feature_count", len(cached["polygons"])), "CACHE_OK"
        except Exception:
            pass

    polygons = []
    raw_feat_count = 0
    offset = 0
    page_size = 1000
    status_note = "LIVE_OK"

    for page in range(12):
        params = {
            "where": "1=1",
            "geometry": KENT_WGS84_BBOX,
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "STATUS",
            "returnGeometry": "true",
            "outSR": "27700",
            "geometryPrecision": "1",
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "f": "geojson",
        }
        try:
            r = session.get(AWI_QUERY_URL, params=params, timeout=40)
            if r.status_code != 200:
                # Fallback to Esri JSON format if f=geojson fails
                params["f"] = "json"
                r = session.get(AWI_QUERY_URL, params=params, timeout=40)
            if r.status_code != 200:
                status_note = f"HTTP_{r.status_code}_PAGE_{page}"
                break

            payload = r.json()
            if "error" in payload:
                status_note = f"ARCGIS_ERR_{payload['error'].get('code', 'unknown')}"
                break

            feats = payload.get("features") or []
            if not feats:
                break
            raw_feat_count += len(feats)

            for feat in feats:
                geom = feat.get("geometry") or {}
                poly_rings = []

                if "coordinates" in geom:
                    # GeoJSON Polygon or MultiPolygon
                    gtype = geom.get("type", "")
                    coords = geom["coordinates"]
                    ring_groups = coords if gtype == "MultiPolygon" else [coords]
                    for grp in ring_groups:
                        for ring in grp:
                            if len(ring) < 4:
                                continue
                            if abs(ring[0][0]) <= 180.0:
                                conv = [wgs84_to_osgb36(pt[0], pt[1]) for pt in ring]
                            else:
                                conv = ring
                            poly_rings.append(decimate_ring_osgb(conv))
                elif "rings" in geom:
                    for ring in geom["rings"]:
                        if len(ring) < 4:
                            continue
                        if abs(ring[0][0]) <= 180.0:
                            conv = [wgs84_to_osgb36(pt[0], pt[1]) for pt in ring]
                        else:
                            conv = ring
                        poly_rings.append(decimate_ring_osgb(conv))

                if poly_rings:
                    polygons.append(poly_rings)

            props = payload.get("properties") or {}
            exceeded = payload.get("exceededTransferLimit", False) or props.get("exceededTransferLimit", False)
            if len(feats) < page_size and not exceeded:
                break
            offset += len(feats)
            time.sleep(0.3)
        except Exception as exc:
            status_note = f"EXC_{type(exc).__name__}"
            break

    if polygons:
        try:
            AWI_CACHE_PATH.write_text(
                json.dumps({"raw_feature_count": raw_feat_count, "polygons": polygons}),
                encoding="utf-8",
            )
        except Exception:
            pass

    return polygons, raw_feat_count, status_note


def identify_callout_monuments(barrows: list) -> list:
    """
    Match the 6 required landmark callouts (Julliberrie's Grave, Jacket's Field, Shrub's Wood,
    Coldrum, Kit's Coty, Addington) with pre-calculated non-overlapping label anchor offsets
    in map pixel space so leader lines never cross or clip.
    """
    targets = [
        ("julliberrie", ["1013000"], ["julliberr"], "Julliberrie's Grave", (18, -48)),
        ("jackets", ["1013071"], ["jacket"], "Jacket's Field", (-138, -36)),
        ("shrubs", ["1012523"], ["shrub"], "Shrub's Wood", (22, 36)),
        ("coldrum", ["1005109"], ["coldrum"], "Coldrum", (-112, -38)),
        ("kits_coty", [], ["kit's coty", "kits coty"], "Kit's Coty", (22, -44)),
        ("addington", [], ["addington", "chestnut street"], "Addington", (-122, 34)),
    ]

    matched = []
    used_refs = set()

    for key, refs, substrs, display_name, (dx, dy) in targets:
        best = None
        for b in barrows:
            ref = str(b.get("reference", ""))
            if ref in used_refs:
                continue
            if ref in refs:
                best = b
                break
        if best is None:
            for b in barrows:
                ref = str(b.get("reference", ""))
                if ref in used_refs:
                    continue
                nm = (b.get("name") or "").lower()
                # Prefer primary "Kit's Coty House" over "Little Kit's Coty" if both present
                if key == "kits_coty" and "little" in nm:
                    continue
                if any(s in nm for s in substrs):
                    best = b
                    break
        if best is None and key == "kits_coty":
            for b in barrows:
                ref = str(b.get("reference", ""))
                if ref not in used_refs and any(s in (b.get("name") or "").lower() for s in substrs):
                    best = b
                    break
        if best is not None:
            used_refs.add(str(best.get("reference", "")))
            matched.append((best, display_name, dx, dy))

    return matched


def render_atlas_svg(summary: dict, polygons: list, raw_awi_count: int, awi_status: str, out_path: Path):
    W, H = 1560, 980
    sans = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
    serif = "Georgia,'Times New Roman',serif"

    barrows = summary.get("all_corridor_barrows") or []
    stats = summary.get("survival_filter_statistics") or {}
    corr = summary.get("corridor_definition_osgb") or {}
    pits = summary.get("lidar_1m_chalk_pit_comparison") or {}

    n_tot = stats.get("n_scheduled_barrows_in_corridor", len(barrows))
    n_in = stats.get("inside_awi_exact_count", sum(1 for b in barrows if b.get("inside_awi_exact")))
    n_edge = stats.get("inside_awi_or_35m_wood_edge_count", n_in)
    n_out = stats.get("outside_awi_count", n_tot - n_in)
    exp_in = stats.get("mc_expected_inside_awi_mean", 7.66)
    awi_share = corr.get("elevation_band_awi_share", 0.1331)
    rate_ratio = stats.get("density_rate_ratio_in_vs_out", 4.60)
    p_val = stats.get("mc_one_sided_p_value", 0.0010)
    dens_in = stats.get("density_inside_awi_per_10km2", 0.0)
    dens_out = stats.get("density_outside_awi_per_10km2", 0.0)
    implied_tot = stats.get("implied_corridor_barrows_at_awi_survival_rate", 180.3)
    implied_miss = stats.get("implied_ploughed_or_unscheduled_deficit", 122.3)
    awi_cnt_label = corr.get("awi_polygon_count", raw_awi_count or len(polygons))

    tile_a = pits.get("tile_a_julliberries_stour") or {}
    tile_b = pits.get("tile_b_arable_north_downs") or {}
    pits_a = tile_a.get("closed_pit_count", 43)
    pits_a_km2 = tile_a.get("pits_per_km2", 10.75)
    pits_b = tile_b.get("closed_pit_count", 12)
    pits_b_km2 = tile_b.get("pits_per_km2", 3.00)

    pct_in = (100.0 * n_in / max(n_tot, 1))

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'style="background:#fbfaf7;font-family:{sans};">',
        '<rect width="100%" height="100%" fill="#fbfaf7"/>',
        # Top editorial header
        '<line x1="44" y1="26" x2="1516" y2="26" stroke="#1e293b" stroke-width="2"/>',
        f'<text x="44" y="58" fill="#0f172a" font-family="{serif}" font-size="26" font-weight="700">'
        'Quarried, Ploughed, or Protected by Trees? The North Downs Barrow Survival Filter</text>',
        '<text x="44" y="83" fill="#475569" font-size="13.5">'
        f'VeritasX Rank 3 Spatial Taphonomy Atlas — {n_tot} Scheduled Prehistoric Barrows across the Medway-to-Dover Corridor '
        f'vs {awi_cnt_label:,} Natural England Ancient Woodland Polygons</text>',
        '<line x1="44" y1="97" x2="1516" y2="97" stroke="#cbd5e1" stroke-width="1"/>',
    ]

    # =========================================================================
    # PANEL A: Map Frame (Left, x=44..1024, y=114..702 -> 980 x 588 px)
    # Aspect ratio of map interior: 81 km x 36 km (2.25 : 1) -> 936 x 416 px!
    # =========================================================================
    mp_box_x, mp_box_y, mp_box_w, mp_box_h = 44, 114, 980, 588
    lines.append(
        f'<rect x="{mp_box_x}" y="{mp_box_y}" width="{mp_box_w}" height="{mp_box_h}" rx="8" '
        'fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="{mp_box_x+22}" y="{mp_box_y+29}" fill="#0f172a" font-family="{serif}" font-size="17" font-weight="700">'
        'A. Medway-to-Dover North Downs Corridor (OSGB36 E 560-638 km, N 135-169 km)</text>'
    )
    lines.append(
        f'<text x="{mp_box_x+22}" y="{mp_box_y+48}" fill="#64748b" font-size="12">'
        f'Ancient Woodland islands ({awi_share*100:.1f}% of 40-210 m elevation band) hold {n_in}/{n_tot} ({pct_in:.1f}%) '
        f'of surviving scheduled barrows ({n_edge}/{n_tot} incl. 35 m wood edge)</text>'
    )

    # Exact aspect-locked map viewport (81 km E-W x 36 km N-S -> 936 x 416 px = 11.5556 px/km)
    vp_x, vp_y, vp_w, vp_h = mp_box_x + 22, mp_box_y + 64, 936, 416
    scale_x = vp_w / (MAP_E1 - MAP_E0)
    scale_y = vp_h / (MAP_N1 - MAP_N0)

    def to_px(e_val: float, n_val: float):
        px = vp_x + (e_val - MAP_E0) * scale_x
        py = vp_y + vp_h - (n_val - MAP_N0) * scale_y
        return px, py

    lines.append(f'<defs><clipPath id="mapClip"><rect x="{vp_x}" y="{vp_y}" width="{vp_w}" height="{vp_h}" rx="4"/></clipPath></defs>')
    lines.append(f'<rect x="{vp_x}" y="{vp_y}" width="{vp_w}" height="{vp_h}" rx="4" fill="#f6f5f0" stroke="#94a3b8" stroke-width="1"/>')

    # 10 km OSGB National Grid lines & labels
    lines.append('<g clip-path="url(#mapClip)">')
    for e_km in range(560, 640, 10):
        gx, _ = to_px(e_km * 1000.0, MAP_N0)
        lines.append(f'<line x1="{gx:.1f}" y1="{vp_y}" x2="{gx:.1f}" y2="{vp_y+vp_h}" stroke="#e5e7eb" stroke-width="0.9"/>')
    for n_km in range(140, 170, 10):
        _, gy = to_px(MAP_E0, n_km * 1000.0)
        lines.append(f'<line x1="{vp_x}" y1="{gy:.1f}" x2="{vp_x+vp_w}" y2="{gy:.1f}" stroke="#e5e7eb" stroke-width="0.9"/>')

    # Study corridor dashed boundary (560-638k, 135-169k)
    cx0, cy1 = to_px(560000.0, 135000.0)
    cx1, cy0 = to_px(638000.0, 169000.0)
    lines.append(
        f'<rect x="{cx0:.1f}" y="{cy0:.1f}" width="{cx1-cx0:.1f}" height="{cy1-cy0:.1f}" '
        'fill="none" stroke="#94a3b8" stroke-dasharray="5,4" stroke-width="1"/>'
    )

    # Render all Ancient Woodland polygons in muted sage green (compound path with evenodd fill)
    if polygons:
        path_chunks = []
        for poly_rings in polygons:
            d_parts = []
            for ring in poly_rings:
                if len(ring) < 3:
                    continue
                pts_str = []
                for idx_pt, (pe, pn) in enumerate(ring):
                    sx = vp_x + (pe - MAP_E0) * scale_x
                    sy = vp_y + vp_h - (pn - MAP_N0) * scale_y
                    cmd = "M" if idx_pt == 0 else "L"
                    pts_str.append(f"{cmd}{sx:.1f},{sy:.1f}")
                pts_str.append("Z")
                d_parts.append("".join(pts_str))
            if d_parts:
                path_chunks.append("".join(d_parts))

        # Batch paths in groups of 400 so browser SVG DOM stays lightweight and ultra-crisp
        batch_sz = 400
        for b_start in range(0, len(path_chunks), batch_sz):
            d_joined = " ".join(path_chunks[b_start:b_start + batch_sz])
            lines.append(
                f'<path d="{d_joined}" fill="#749c75" fill-opacity="0.52" fill-rule="evenodd" '
                'stroke="#4d734f" stroke-width="0.35" stroke-opacity="0.55"/>'
            )
    else:
        lines.append(
            f'<text x="{vp_x + vp_w/2}" y="{vp_y + vp_h/2}" fill="#64748b" font-size="13" text-anchor="middle">'
            f'AWI polygon layer unavailable ({esc(awi_status)}) — showing scheduled barrow positions</text>'
        )

    # Render the two 2km x 2km 1m LiDAR chalk-pit sample boxes
    for t_obj, t_lbl, t_col in [
        (tile_a, "1m Pit Tile A: Chilham (43 pits)", "#b45309"),
        (tile_b, "1m Pit Tile B: Arable Downs (12 pits)", "#475569"),
    ]:
        bbox = t_obj.get("bbox_osgb")
        if bbox and len(bbox) == 4:
            bx0, by1 = to_px(bbox[0], bbox[1])
            bx1, by0 = to_px(bbox[2], bbox[3])
            lines.append(
                f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{max(4.0, bx1-bx0):.1f}" height="{max(4.0, by1-by0):.1f}" '
                f'fill="none" stroke="{t_col}" stroke-width="1.6" stroke-dasharray="2,2"/>'
            )

    # Render 38 km Medway-to-Stour gap reference bracket lightly across top of map
    med_x, _ = to_px(566000.0, 160000.0)
    sto_x, _ = to_px(607740.0, 160000.0)
    br_y = vp_y + 22
    lines.append(f'<line x1="{med_x:.1f}" y1="{br_y}" x2="{sto_x:.1f}" y2="{br_y}" stroke="#64748b" stroke-width="1.1" stroke-dasharray="3,3"/>')
    lines.append(f'<line x1="{med_x:.1f}" y1="{br_y-4}" x2="{med_x:.1f}" y2="{br_y+4}" stroke="#64748b" stroke-width="1.2"/>')
    lines.append(f'<line x1="{sto_x:.1f}" y1="{br_y-4}" x2="{sto_x:.1f}" y2="{br_y+4}" stroke="#64748b" stroke-width="1.2"/>')
    lines.append(
        f'<text x="{0.5*(med_x+sto_x):.1f}" y="{br_y-6}" fill="#475569" font-size="10.5" font-style="italic" text-anchor="middle">'
        '~38 km Medway-to-Stour Long Barrow Gap (Arable Chalk &amp; Clay-with-Flints)</text>'
    )

    # Plot round barrows first, then long/oval diamonds on top
    ordered_barrows = sorted(barrows, key=lambda b: (1 if b.get("type") == "long_or_oval" else 0, 1 if b.get("inside_awi_exact") else 0))
    for b in ordered_barrows:
        bx, by = to_px(b["easting"], b["northing"])
        in_awi = bool(b.get("inside_awi_exact"))
        is_long = b.get("type") == "long_or_oval"
        fill_c = "#d9483b" if in_awi else "#3b6998"
        stroke_c = "#ffffff"
        if is_long:
            r_d = 6.8
            lines.append(
                f'<polygon points="{bx:.1f},{by-r_d:.1f} {bx+r_d:.1f},{by:.1f} {bx:.1f},{by+r_d:.1f} {bx-r_d:.1f},{by:.1f}" '
                f'fill="{fill_c}" stroke="{stroke_c}" stroke-width="1.5"/>'
            )
        else:
            lines.append(
                f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.6" fill="{fill_c}" fill-opacity="0.90" stroke="{stroke_c}" stroke-width="1.2"/>'
            )

    # Crisp non-overlapping callouts for the 6 named monuments
    callouts = identify_callout_monuments(barrows)
    for b, disp_lbl, dx, dy in callouts:
        bx, by = to_px(b["easting"], b["northing"])
        lx = min(max(bx + dx, vp_x + 8), vp_x + vp_w - 132)
        ly = min(max(by + dy, vp_y + 20), vp_y + vp_h - 10)
        in_awi = bool(b.get("inside_awi_exact"))
        tag_col = "#b91c1c" if in_awi else "#1e40af"
        box_w = max(92, int(len(disp_lbl) * 6.5) + 16)
        if dx < 0:
            box_x = min(max(bx + dx, vp_x + 6), vp_x + vp_w - box_w - 6)
            anchor_x = box_x + box_w
        else:
            box_x = min(max(bx + dx, vp_x + 6), vp_x + vp_w - box_w - 6)
            anchor_x = box_x
        box_y = ly - 14
        lines.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{anchor_x:.1f}" y2="{box_y+9:.1f}" stroke="#1e293b" stroke-width="1.2"/>')
        lines.append(
            f'<rect x="{box_x:.1f}" y="{box_y:.1f}" width="{box_w}" height="19" rx="3" '
            f'fill="#ffffff" fill-opacity="0.94" stroke="{tag_col}" stroke-width="1.1"/>'
        )
        lines.append(
            f'<text x="{box_x + box_w/2:.1f}" y="{box_y+13.2:.1f}" fill="#0f172a" font-size="10.5" font-weight="700" text-anchor="middle">'
            f'{esc(disp_lbl)}</text>'
        )

    lines.append("</g>")  # end mapClip

    # OSGB Grid Axis Tick Labels outside viewport
    for e_km in range(560, 640, 10):
        gx, _ = to_px(e_km * 1000.0, MAP_N0)
        lines.append(f'<text x="{gx:.1f}" y="{vp_y+vp_h+15}" fill="#64748b" font-size="10" text-anchor="middle">{e_km}k E</text>')
    for n_km in range(140, 170, 10):
        _, gy = to_px(MAP_E0, n_km * 1000.0)
        lines.append(f'<text x="{vp_x+vp_w-6}" y="{gy-4:.1f}" fill="#64748b" font-size="9.5" text-anchor="end">{n_km}k N</text>')

    # Scale bar (10 km) + Map Legend inside bottom strip of Panel A (y = mp_box_y + 506 .. 576)
    leg_y = mp_box_y + 522
    sb_w = 10000.0 * scale_x
    lines.append(f'<line x1="{vp_x}" y1="{leg_y}" x2="{vp_x+sb_w:.1f}" y2="{leg_y}" stroke="#1e293b" stroke-width="2.5"/>')
    lines.append(f'<line x1="{vp_x}" y1="{leg_y-4}" x2="{vp_x}" y2="{leg_y+4}" stroke="#1e293b" stroke-width="2"/>')
    lines.append(f'<line x1="{vp_x+sb_w:.1f}" y1="{leg_y-4}" x2="{vp_x+sb_w:.1f}" y2="{leg_y+4}" stroke="#1e293b" stroke-width="2"/>')
    lines.append(f'<text x="{vp_x + sb_w/2:.1f}" y="{leg_y+15}" fill="#334155" font-size="10.5" font-weight="600" text-anchor="middle">10 km</text>')

    # Map Legend items
    mx0 = vp_x + 145
    lines.append(f'<rect x="{mx0}" y="{leg_y-8}" width="16" height="12" rx="2" fill="#749c75" fill-opacity="0.6" stroke="#4d734f" stroke-width="0.8"/>')
    lines.append(f'<text x="{mx0+22}" y="{leg_y+2}" fill="#1e293b" font-size="11.2">Ancient Woodland (n={awi_cnt_label:,})</text>')

    mx1 = mx0 + 215
    lines.append(f'<circle cx="{mx1+6}" cy="{leg_y-2}" r="5" fill="#d9483b" stroke="#ffffff" stroke-width="1.2"/>')
    lines.append(f'<text x="{mx1+17}" y="{leg_y+2}" fill="#1e293b" font-size="11.2" font-weight="600">Inside AWI (n={n_in})</text>')

    mx2 = mx1 + 148
    lines.append(f'<circle cx="{mx2+6}" cy="{leg_y-2}" r="5" fill="#3b6998" stroke="#ffffff" stroke-width="1.2"/>')
    lines.append(f'<text x="{mx2+17}" y="{leg_y+2}" fill="#1e293b" font-size="11.2" font-weight="600">Outside AWI (n={n_out})</text>')

    mx3 = mx2 + 158
    lines.append(
        f'<polygon points="{mx3+7},{leg_y-9} {mx3+14},{leg_y-2} {mx3+7},{leg_y+5} {mx3},{leg_y-2}" '
        'fill="#d9483b" stroke="#1e293b" stroke-width="1"/>'
    )
    lines.append(f'<text x="{mx3+20}" y="{leg_y+2}" fill="#1e293b" font-size="11.2">Diamond = Long / Oval / Megalithic Barrow</text>')

    # Sub-note on 2km pit tiles
    lines.append(
        f'<text x="{mx0}" y="{leg_y+24}" fill="#64748b" font-size="10.8">'
        'Dashed 2×2 km squares mark 1 m LiDAR closed-depression audit tiles (Chilham TR0753 vs Throwley/Doddington Arable Downs TQ9555).</text>'
    )

    # =========================================================================
    # PANEL B (RIGHT): Statistical Comparisons (x=1044..1516, y=114..702 -> 472 x 588 px)
    # =========================================================================
    rp_x, rp_y, rp_w, rp_h = 1044, 114, 472, 588
    lines.append(
        f'<rect x="{rp_x}" y="{rp_y}" width="{rp_w}" height="{rp_h}" rx="8" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="{rp_x+22}" y="{rp_y+29}" fill="#0f172a" font-family="{serif}" font-size="17" font-weight="700">'
        'B. Woodland Enrichment &amp; 1 m Pit Density</text>'
    )

    # --- Sub-chart B1: Observed vs Expected Barrows Inside Ancient Woodland ---
    b1_y = rp_y + 56
    lines.append(
        f'<text x="{rp_x+22}" y="{b1_y}" fill="#1e293b" font-size="12.5" font-weight="700">'
        f'1. Ancient Woodland Share — Study Sample (n={n_tot} barrows)</text>'
    )
    lines.append(
        f'<text x="{rp_x+22}" y="{b1_y+17}" fill="#64748b" font-size="11">'
        f'1,000 Monte Carlo draws at {awi_share*100:.2f}% elevation-matched AWI area share</text>'
    )

    bar_x0 = rp_x + 150
    bar_max_w = 225  # max scale = 30 barrows
    max_cnt_scale = 30.0

    b1_rows = [
        ("Observed (Exact AWI)", float(n_in), f"{n_in} ({pct_in:.1f}%)", "#d9483b"),
        ("Incl. 35 m Wood Edge", float(n_edge), f"{n_edge} ({100.0*n_edge/max(n_tot,1):.1f}%)", "#ea580c"),
        ("Null Expected (Mean)", float(exp_in), f"{exp_in:.2f} ({awi_share*100:.1f}%)", "#64748b"),
    ]
    for idx_r, (rlbl, rval, rtxt, rcol) in enumerate(b1_rows):
        ry = b1_y + 34 + idx_r * 34
        bw = max(3.0, min(bar_max_w, (rval / max_cnt_scale) * bar_max_w))
        lines.append(f'<text x="{bar_x0-10}" y="{ry+13}" fill="#334155" font-size="11.2" font-weight="600" text-anchor="end">{rlbl}</text>')
        lines.append(f'<line x1="{bar_x0}" y1="{ry+9}" x2="{bar_x0+bw:.1f}" y2="{ry+9}" stroke="{rcol}" stroke-width="5" stroke-linecap="round"/>')
        lines.append(f'<circle cx="{bar_x0+bw:.1f}" cy="{ry+9}" r="6.5" fill="{rcol}"/>')
        lines.append(f'<text x="{bar_x0+bw+12:.1f}" y="{ry+13}" fill="#0f172a" font-size="11.5" font-weight="700">{rtxt}</text>')

    # Callout badge for 4.60x Rate Ratio
    badge_y = b1_y + 142
    lines.append(
        f'<rect x="{rp_x+22}" y="{badge_y}" width="{rp_w-44}" height="64" rx="6" fill="#fef2f2" stroke="#fecaca" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="{rp_x+36}" y="{badge_y+24}" fill="#991b1b" font-size="14" font-weight="700">'
        f'Survival / Scheduling Rate Ratio: {rate_ratio:.2f}× (MC p = {p_val:.4f})</text>'
    )
    lines.append(
        f'<text x="{rp_x+36}" y="{badge_y+45}" fill="#7f1d1d" font-size="11.2">'
        f'Density: {dens_in:.2f} vs {dens_out:.2f}/10 km² · ~{implied_tot:.0f} implied (~{implied_miss:.0f} gap)</text>'
    )

    lines.append(f'<line x1="{rp_x+22}" y1="{badge_y+82}" x2="{rp_x+rp_w-22}" y2="{badge_y+82}" stroke="#e2e8f0" stroke-width="1"/>')

    # --- Sub-chart B2: Stour & Medway Positive Control Audit Table ---
    b2_y = badge_y + 104
    lines.append(
        f'<text x="{rp_x+22}" y="{b2_y}" fill="#1e293b" font-size="12.5" font-weight="700">'
        '2. Stour vs Medway Long/Oval Barrow Taphonomy</text>'
    )
    ctrl_rows = [
        ("Jacket's Field (1013071)", "Inside AWI wood", "Discovered 1970; intact 70 m mound", "#d9483b"),
        ("Shrub's Wood (1012523)", "Inside AWI wood", "Recorded late 1960s; intact oval mound", "#d9483b"),
        ("Julliberrie's Grave (1013000)", "Unploughed spur", "Outside AWI; NNW end chalk-quarried", "#3b6998"),
        ("Coldrum / Medway group", "Scarp / field edge", "Sarsen megaliths resisted plough flattening", "#3b6998"),
    ]
    for ci, (cname, cstat, cnote, ccol) in enumerate(ctrl_rows):
        cy = b2_y + 22 + ci * 27
        lines.append(f'<circle cx="{rp_x+29}" cy="{cy-4}" r="4.5" fill="{ccol}"/>')
        lines.append(f'<text x="{rp_x+40}" y="{cy}" fill="#0f172a" font-size="11" font-weight="700">{esc(cname)}</text>')
        lines.append(f'<text x="{rp_x+218}" y="{cy}" fill="#475569" font-size="10.6">{esc(cnote)}</text>')

    lines.append(f'<line x1="{rp_x+22}" y1="{b2_y+134}" x2="{rp_x+rp_w-22}" y2="{b2_y+134}" stroke="#e2e8f0" stroke-width="1"/>')

    # --- Sub-chart B3: 1 m LiDAR Closed Chalk / Marl Pit Density ---
    b3_y = b2_y + 158
    lines.append(
        f'<text x="{rp_x+22}" y="{b3_y}" fill="#1e293b" font-size="12.5" font-weight="700">'
        '3. 1 m LiDAR Closed Chalk/Marl Pits (&gt;=0.8 m deep, 4 km² sample tiles)</text>'
    )

    pit_max = max(float(pits_a), float(pits_b), 50.0)
    pit_bar_x0 = rp_x + 178
    pit_bar_w = 185
    pit_rows = [
        ("Chilham / Julliberrie (TR0753)", float(pits_a), f"{pits_a} pits ({pits_a_km2:.2f}/km²)", "#b45309"),
        ("Arable North Downs (TQ9555)", float(pits_b), f"{pits_b} pits ({pits_b_km2:.2f}/km²)", "#475569"),
    ]
    for pi, (plbl, pval, ptxt, pcol) in enumerate(pit_rows):
        py = b3_y + 20 + pi * 34
        pw = max(4.0, (pval / pit_max) * pit_bar_w)
        lines.append(f'<text x="{pit_bar_x0-10}" y="{py+14}" fill="#334155" font-size="11" font-weight="600" text-anchor="end">{plbl}</text>')
        lines.append(f'<rect x="{pit_bar_x0}" y="{py+2}" width="{pw:.1f}" height="16" rx="3" fill="{pcol}"/>')
        lines.append(f'<text x="{pit_bar_x0+pw+10:.1f}" y="{py+14}" fill="#0f172a" font-size="11.2" font-weight="700">{ptxt}</text>')

    lines.append(
        f'<text x="{rp_x+22}" y="{b3_y+94}" fill="#64748b" font-size="10.4">'
        'Valley-side chalk scarps (Chilham) preserve deep open quarries; arable</text>'
        f'<text x="{rp_x+22}" y="{b3_y+108}" fill="#64748b" font-size="10.4">'
        'plateaus plough-infill shallow pits and barrow mounds alike.</text>'
    )

    # =========================================================================
    # BOTTOM STRIP (Full Width): Synthesis (Left) + Explicit "What This Cannot Prove" (Right)
    # y = 720 .. 954
    # =========================================================================
    lines.append(
        '<rect x="44" y="720" width="716" height="232" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>'
    )
    lines.append(
        f'<text x="66" y="748" fill="#0f172a" font-family="{serif}" font-size="16" font-weight="700">'
        'Why the 38 km Medway–Stour "Cultural Gap" Is Heavily Taphonomic</text>'
    )
    syn_lines = [
        f'• Ancient Woodland occupies just {awi_share*100:.1f}% of the 40–210 m North Downs elevation band yet shelters {n_in} of {n_tot} ({pct_in:.1f}%)',
        f'  scheduled barrows ({n_edge}/{n_tot} including woodland margins) — a {rate_ratio:.2f}× enrichment (Monte Carlo p = {p_val:.4f}).',
        '• Both unquarried earthen mounds in the Stour group (Jacket\'s Field &amp; Shrub\'s Wood) escaped discovery until',
        '  1969–1970 solely because woodland canopy spared them from centuries of mouldboard and deep tractor ploughing.',
        '• In the Medway group, massive sarsen chambers anchored monument survival in open farmland; across East Kent,',
        '  where builders constructed turf-and-chalk unchambered mounds without megalithic kerbs, non-wooded mounds',
        f'  were systematically levelled — leaving an implied corridor deficit of ~{implied_miss:.0f} ploughed-out or unscheduled barrows.',
    ]
    for si, stxt in enumerate(syn_lines):
        lines.append(f'<text x="66" y="{776 + si * 23}" fill="#334155" font-size="12">{stxt}</text>')

    # Right Bottom Box: Explicit "What This Cannot Prove"
    lines.append(
        '<rect x="780" y="720" width="736" height="232" rx="8" fill="#fffbeb" stroke="#fcd34d" stroke-width="1.3"/>'
    )
    lines.append(
        f'<text x="802" y="748" fill="#92400e" font-family="{serif}" font-size="16" font-weight="700">'
        'What This Cannot Prove (Epistemic Boundary)</text>'
    )
    ep_lines = [
        '1. Historic England Scheduling Bias vs Physical Survival: NHLE scheduling strongly favours upstanding earthworks',
        '   (preserved under trees) over ploughed-flat ring-ditch cropmarks known from aerial photography in the Kent HER.',
        f'   The {rate_ratio:.2f}× ratio therefore measures combined [earthwork survival × scheduling selection], not physical loss alone.',
        '2. Woodland Boundary Drift: Natural England\'s Ancient Woodland Inventory maps continuous wood cover since AD 1600.',
        '   Neolithic/Bronze Age barrows were likely built in cleared grazing corridors that regenerated into secondary woodland',
        '   before AD 1600, while other medieval woods were grubbed out in the 18th–19th centuries.',
        '3. Undated LiDAR Hollows &amp; Unexcavated Cropmarks: Closed 1 m LiDAR depressions (43 vs 12) predominantly reflect',
        '   post-medieval chalk marl pits and deneholes, and linear/oval cropmarks cannot be dated without excavation.',
    ]
    for ei, etxt in enumerate(ep_lines):
        lines.append(f'<text x="802" y="{775 + ei * 21}" fill="#78350f" font-size="11.6">{etxt}</text>')

    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    t0 = time.time()
    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(f"Expected Rank 3 summary JSON at {SUMMARY_PATH}")

    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    polygons, raw_cnt, awi_status = fetch_awi_polygons(session)
    print(f"AWI polygons ready: {len(polygons)} simplified features (raw={raw_cnt}, status={awi_status})")

    render_atlas_svg(summary, polygons, raw_cnt, awi_status, OUT_SVG)
    print(f"Rendered publication SVG ({OUT_SVG.stat().st_size / 1024:.1f} KB) in {time.time() - t0:.2f}s -> {OUT_SVG}")


if __name__ == "__main__":
    main()
