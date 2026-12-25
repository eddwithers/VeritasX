#!/usr/bin/env python3
"""
VeritasX Fastlane — Rank 3: North Downs Ancient Woodland & Chalk-Pit Survival Filter
Self-contained Python 3 triage script.
Allowed imports ONLY: stdlib, numpy, PIL, requests, lxml.
"""

import io
import json
import math
import re
import time
from pathlib import Path

import numpy as np
import requests
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
SUMMARY_PATH = BASE_DIR / "rank3_summary.json"
CACHE_BARROWS = BASE_DIR / "kent_barrows_osgb.json"

USER_AGENT = "VeritasX-Research-Triage/1.0 (Canterbury; OGLv3 open-data study)"
PLANNING_URL = "https://www.planning.data.gov.uk/entity.json"
AWI_QUERY_URL = (
    "https://services.arcgis.com/JJzESW51TqeY9uat/arcgis/rest/services/"
    "Ancient_Woodland_England/FeatureServer/0/query"
)
WCS_1M_URL = (
    "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-1m/wcs"
    "?service=WCS&version=2.0.1&request=GetCoverage"
    "&CoverageId=13787b9a-26a4-4775-8523-806d13af58fc__Lidar_Composite_Elevation_DTM_1m"
)
WCS_2M_URL = (
    "https://environment.data.gov.uk/spatialdata/lidar-composite-digital-terrain-model-dtm-2m/wcs"
    "?service=WCS&version=2.0.1&request=GetCoverage"
    "&CoverageId=09ea3b37-df3a-4e8b-ac69-fb0842227b04__Lidar_Composite_Elevation_DTM_2m"
)

# North Downs & East Kent study corridor (Medway Megaliths -> Stour -> East Kent Downs)
# EPSG:27700: E 560,000..638,000 (78 km) x N 135,000..169,000 (34 km) = 2,652 km^2 box
CORRIDOR_E0, CORRIDOR_E1 = 560000.0, 638000.0
CORRIDOR_N0, CORRIDOR_N1 = 135000.0, 169000.0

N_MC_SIMS = 1000
RNG_SEED = 20261226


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


def fetch_corridor_barrows(session: requests.Session, http_log: list) -> list:
    if CACHE_BARROWS.exists():
        try:
            cached = json.loads(CACHE_BARROWS.read_text(encoding="utf-8"))
            if len(cached) >= 8:
                return cached
        except Exception:
            pass

    barrow_pat = re.compile(
        r"\b(long barrow|oval barrow|round barrow|bowl barrow|bell barrow|disc barrow|barrow cemetery|megalithic|chambered tomb)\b",
        re.IGNORECASE,
    )
    exclude_pat = re.compile(r"\b(roman barrow|anglo-saxon barrow|saxon barrow)\b", re.IGNORECASE)
    pt_pat = re.compile(r"POINT\s*\(\s*([-0-9.]+)\s+([-0-9.]+)\s*\)")

    anchor_set = {"1013000", "1013071", "1012523", "1005109"}
    found = {}
    offset = 0
    limit = 500
    for page in range(45):
        r = session.get(
            PLANNING_URL,
            params={"dataset": "scheduled-monument", "limit": limit, "offset": offset},
            timeout=25,
        )
        if page == 0 or r.status_code != 200:
            http_log.append({"step": f"planning_page_{page}", "status": r.status_code})
        if r.status_code != 200:
            break
        ents = r.json().get("entities", [])
        if not ents:
            break
        for ent in ents:
            ref = str(ent.get("reference") or "")
            name = ent.get("name") or ""
            if ref not in anchor_set:
                if not barrow_pat.search(name) or exclude_pat.search(name):
                    continue
            m = pt_pat.search(ent.get("point") or "")
            if not m:
                continue
            lon, lat = float(m.group(1)), float(m.group(2))
            e, n = wgs84_to_osgb36(lon, lat)
            if not (CORRIDOR_E0 <= e <= CORRIDOR_E1 and CORRIDOR_N0 <= n <= CORRIDOR_N1):
                continue
            btype = (
                "long_or_oval"
                if re.search(r"\b(long barrow|oval barrow|megalithic|coldrum)\b", name, re.I) or ref in anchor_set
                else "round_barrow"
            )
            found[ref] = {
                "reference": ref,
                "name": name,
                "type": btype,
                "lon": round(lon, 6),
                "lat": round(lat, 6),
                "easting": round(e, 1),
                "northing": round(n, 1),
            }
        if len(ents) < limit:
            break
        offset += limit

    out = sorted(found.values(), key=lambda x: x["reference"])
    CACHE_BARROWS.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def fetch_awi_polygons_osgb(session: requests.Session, http_log: list):
    """
    Fetch Natural England Ancient Woodland Inventory polygons clipped to North Downs / Kent corridor
    directly in EPSG:27700 (`outSR=27700`) via ArcGIS REST FeatureServer pagination (`resultOffset`).
    Falls back to WGS84 conversion if `outSR=27700` returns lon/lat.
    Each polygon is stored as list of rings (outer + holes) with precomputed bbox for fast ray-casting.
    """
    polygons = []
    offset = 0
    page_size = 1000
    max_pages = 12
    total_bytes = 0

    for page in range(max_pages):
        params = {
            "where": "1=1",
            "geometry": f"{int(CORRIDOR_E0)},{int(CORRIDOR_N0)},{int(CORRIDOR_E1)},{int(CORRIDOR_N1)}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "27700",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "NAME,STATUS,THEMNAME",
            "returnGeometry": "true",
            "outSR": "27700",
            "geometryPrecision": "1",
            "resultOffset": offset,
            "resultRecordCount": page_size,
            "f": "json",
        }
        try:
            r = session.get(AWI_QUERY_URL, params=params, timeout=35)
            total_bytes += len(r.content)
            http_log.append({
                "step": f"awi_page_{page}",
                "status": r.status_code,
                "bytes": len(r.content),
            })
            if r.status_code != 200:
                break
            payload = r.json()
            if "error" in payload:
                http_log.append({"step": f"awi_error_{page}", "detail": payload["error"]})
                break
            feats = payload.get("features") or []
            if not feats:
                break

            for feat in feats:
                geom = feat.get("geometry") or {}
                rings_raw = geom.get("rings") or []
                if not rings_raw:
                    continue
                rings_np = []
                min_x, min_y, max_x, max_y = 1e12, 1e12, -1e12, -1e12
                for ring in rings_raw:
                    if len(ring) < 4:
                        continue
                    arr = np.array(ring, dtype=np.float64)
                    # Sanity-check if coordinates came back as lon/lat instead of OSGB36
                    if np.max(np.abs(arr[:, 0])) <= 180.0:
                        conv = [wgs84_to_osgb36(float(pt[0]), float(pt[1])) for pt in arr]
                        arr = np.array(conv, dtype=np.float64)
                    min_x = min(min_x, float(np.min(arr[:, 0])))
                    max_x = max(max_x, float(np.max(arr[:, 0])))
                    min_y = min(min_y, float(np.min(arr[:, 1])))
                    max_y = max(max_y, float(np.max(arr[:, 1])))
                    rings_np.append(arr)
                if rings_np:
                    attrs = feat.get("attributes") or {}
                    polygons.append({
                        "bbox": (min_x, min_y, max_x, max_y),
                        "rings": rings_np,
                        "status": attrs.get("STATUS") or attrs.get("THEMNAME") or "AWI",
                    })

            exceeded = payload.get("exceededTransferLimit", False)
            if len(feats) < page_size and not exceeded:
                break
            offset += len(feats)
        except Exception as exc:
            http_log.append({"step": f"awi_page_{page}", "error": f"{type(exc).__name__}:{exc}"})
            break

    return polygons, total_bytes


def ring_signed_area(ring: np.ndarray) -> float:
    x = ring[:, 0]
    y = ring[:, 1]
    return 0.5 * float(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))


def clip_polygon_area_in_corridor(polygons: list) -> float:
    """Approximate total AWI area (m^2) whose centroid lies within the corridor box using Shoelace formula."""
    total_m2 = 0.0
    for poly in polygons:
        bx0, by0, bx1, by1 = poly["bbox"]
        cx, cy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)
        if not (CORRIDOR_E0 <= cx <= CORRIDOR_E1 and CORRIDOR_N0 <= cy <= CORRIDOR_N1):
            continue
        poly_area = 0.0
        for idx, ring in enumerate(poly["rings"]):
            sa = ring_signed_area(ring)
            if idx == 0:
                poly_area += abs(sa)
            else:
                outer_sa = ring_signed_area(poly["rings"][0])
                if sa * outer_sa < 0:
                    poly_area -= abs(sa)
                else:
                    poly_area += abs(sa)
        total_m2 += max(0.0, poly_area)
    return total_m2


def point_in_ring(px: float, py: float, ring: np.ndarray) -> bool:
    """Pure-Python/numpy ray-casting point-in-ring test."""
    x1 = ring[:-1, 0]
    y1 = ring[:-1, 1]
    x2 = ring[1:, 0]
    y2 = ring[1:, 1]
    cond = (y1 > py) != (y2 > py)
    if not np.any(cond):
        return False
    x_int = x1[cond] + (py - y1[cond]) * (x2[cond] - x1[cond]) / (y2[cond] - y1[cond])
    return bool((np.sum(px < x_int) % 2) == 1)


def point_in_awi(px: float, py: float, polygons: list, buffer_m: float = 0.0) -> bool:
    """
    Exact even-odd ray-casting across AWI rings (handles multi-part outer rings and interior holes).
    If buffer_m > 0, also returns True if point lies within buffer_m of an AWI vertex/edge (woodland edge).
    """
    for poly in polygons:
        bx0, by0, bx1, by1 = poly["bbox"]
        if px < bx0 - buffer_m or px > bx1 + buffer_m or py < by0 - buffer_m or py > by1 + buffer_m:
            continue
        inside_parity = False
        for ring in poly["rings"]:
            if point_in_ring(px, py, ring):
                inside_parity = not inside_parity
        if inside_parity:
            return True
        if buffer_m > 0.0:
            for ring in poly["rings"]:
                d2 = np.min((ring[:, 0] - px) ** 2 + (ring[:, 1] - py) ** 2)
                if d2 <= buffer_m * buffer_m:
                    return True
    return False


def sample_corridor_elevation_grid(session: requests.Session, polygons: list, http_log: list):
    """
    Sample a stratified 16 x 8 = 128 grid of tiny 2m DTM 20x20m stamps across the Medway-to-Dover
    corridor (< 250 KB total network traffic) to measure the elevation-matched (40-230 m OD)
    land fraction inside vs outside Ancient Woodland (filtering out sea/estuary/low marsh).
    """
    es = np.linspace(CORRIDOR_E0 + 2000, CORRIDOR_E1 - 2000, 16)
    ns = np.linspace(CORRIDOR_N0 + 2000, CORRIDOR_N1 - 2000, 8)

    samples = []
    bytes_used = 0
    for e_pt in es:
        for n_pt in ns:
            e0 = int(round(e_pt / 2.0) * 2) - 10
            n0 = int(round(n_pt / 2.0) * 2) - 10
            url = f"{WCS_2M_URL}&subset=E({e0},{e0+20})&subset=N({n0},{n0+20})&format=image/tiff"
            try:
                r = None
                for att in range(3):
                    time.sleep(0.35 if att == 0 else 4 * att)
                    r = session.get(url, timeout=20)
                    if r.status_code == 200 or r.status_code not in (429, 502, 503, 504):
                        break
                bytes_used += len(r.content)
                if r.status_code != 200:
                    continue
                arr = np.array(Image.open(io.BytesIO(r.content)), dtype=np.float32)
                arr[arr < -1000.0] = np.nan
                if not np.any(np.isfinite(arr)):
                    continue
                z_med = float(np.nanmedian(arr))
                in_w = point_in_awi(float(e_pt), float(n_pt), polygons, buffer_m=0.0)
                samples.append({"e": float(e_pt), "n": float(n_pt), "z": z_med, "in_awi": in_w})
            except Exception:
                continue

    http_log.append({"step": "elevation_stratified_grid", "n_valid_land_points": len(samples), "bytes": bytes_used})
    return samples, bytes_used


def fetch_barrow_elevations(session: requests.Session, barrows: list) -> int:
    bytes_used = 0
    for b in barrows:
        e0 = int(round(b["easting"] / 2.0) * 2) - 10
        n0 = int(round(b["northing"] / 2.0) * 2) - 10
        url = f"{WCS_2M_URL}&subset=E({e0},{e0+20})&subset=N({n0},{n0+20})&format=image/tiff"
        try:
            r = None
            for att in range(3):
                time.sleep(0.35 if att == 0 else 4 * att)
                r = session.get(url, timeout=20)
                if r.status_code == 200 or r.status_code not in (429, 502, 503, 504):
                    break
            bytes_used += len(r.content)
            if r.status_code == 200:
                arr = np.array(Image.open(io.BytesIO(r.content)), dtype=np.float32)
                arr[arr < -1000.0] = np.nan
                b["elevation_m"] = round(float(np.nanmedian(arr)), 2) if np.any(np.isfinite(arr)) else None
            else:
                b["elevation_m"] = None
        except Exception:
            b["elevation_m"] = None
    return bytes_used


def detect_chalk_pits_1m(session: requests.Session, label: str, center_e: int, center_n: int, http_log: list):
    """
    Fetch a 2 km x 2 km (2000 x 2000 @ 1 m = ~16 MB) EA 1 m DTM tile and detect closed chalk/marl pits
    using pure-numpy block/sliding-window morphology:
    1) Downsample 2x2 to 2 m (1000 x 1000) to suppress 1 m lidar tree-root/plough-furrow speckle.
    2) Compute surrounding 14 m & 26 m 8-compass-direction rim relief.
    3) Flag closed depressions >= 0.80 m deep below surrounding rim on >= 7 of 8 compass directions,
       deduplicated via 20 m cell non-maximum suppression so each quarry/marl pit is counted once.
    """
    half = 1000  # 2000m x 2000m = 4.0 km^2
    e0, e1 = center_e - half, center_e + half
    n0, n1 = center_n - half, center_n + half
    url = f"{WCS_1M_URL}&subset=E({e0},{e1})&subset=N({n0},{n1})&format=image/tiff"

    r = None
    for att in range(4):
        time.sleep(3.0 if att == 0 else 8 * att)
        r = session.get(url, timeout=50)
        if r.status_code == 200 or r.status_code not in (429, 502, 503, 504):
            break
    b_len = len(r.content)
    http_log.append({"step": f"1m_sink_{label}", "status": r.status_code, "bytes": b_len})
    if r.status_code != 200:
        return {"tile_label": label, "status": r.status_code, "error": "WCS_fetch_failed"}, b_len

    arr1m = np.array(Image.open(io.BytesIO(r.content)), dtype=np.float32)
    del r
    arr1m[arr1m < -1000.0] = np.nan
    valid_frac = float(np.mean(np.isfinite(arr1m)))
    if valid_frac < 0.60 or arr1m.shape[0] < 1000:
        return {"tile_label": label, "valid_fraction": round(valid_frac, 3), "error": "low_coverage"}, b_len

    # 2x2 mean pooling -> 2m grid (1000 x 1000)
    H2 = (arr1m.shape[0] // 2) * 2
    W2 = (arr1m.shape[1] // 2) * 2
    a2 = 0.25 * (
        arr1m[0:H2:2, 0:W2:2]
        + arr1m[1:H2:2, 0:W2:2]
        + arr1m[0:H2:2, 1:W2:2]
        + arr1m[1:H2:2, 1:W2:2]
    )
    del arr1m

    dirs = [(-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)]
    pad = 15
    core = a2[pad:-pad, pad:-pad]
    rim_14_higher = np.zeros(core.shape, dtype=np.int16)
    rim_26_higher = np.zeros(core.shape, dtype=np.int16)
    rim_diffs = []

    for dr, dc in dirs:
        s1 = a2[pad + dr * 7:a2.shape[0] - pad + dr * 7, pad + dc * 7:a2.shape[1] - pad + dc * 7]
        s2 = a2[pad + dr * 13:a2.shape[0] - pad + dr * 13, pad + dc * 13:a2.shape[1] - pad + dc * 13]
        d1 = s1 - core
        d2 = s2 - core
        rim_14_higher += (d1 >= 0.45).astype(np.int16)
        rim_26_higher += (d2 >= 0.75).astype(np.int16)
        rim_diffs.append(np.maximum(np.where(np.isfinite(d1), d1, 0.0), np.where(np.isfinite(d2), d2, 0.0)))

    median_depth = np.median(np.stack(rim_diffs, axis=0), axis=0)
    pit_mask = np.isfinite(core) & (rim_26_higher >= 7) & (rim_14_higher >= 6) & (median_depth >= 0.80)

    # Deduplicate pit pixels into discrete pit features using 20m x 20m (10x10 px @ 2m) non-maximum suppression cells
    cell = 10
    hc = (pit_mask.shape[0] // cell) * cell
    wc = (pit_mask.shape[1] // cell) * cell
    pm_crop = pit_mask[:hc, :wc].reshape(hc // cell, cell, wc // cell, cell)
    md_crop = np.where(pit_mask[:hc, :wc], median_depth[:hc, :wc], 0.0).reshape(hc // cell, cell, wc // cell, cell)
    cell_has_pit = np.any(pm_crop, axis=(1, 3))
    cell_max_depth = np.max(md_crop, axis=(1, 3))

    # Suppress adjacent 20m cells keeping local depth peak in 3x3 cell window (60m spacing)
    padded_d = np.pad(cell_max_depth, 1, constant_values=0.0)
    is_peak = cell_has_pit.copy()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            neigh = padded_d[1 + dr:1 + dr + cell_max_depth.shape[0], 1 + dc:1 + dc + cell_max_depth.shape[1]]
            is_peak &= (cell_max_depth > neigh) | ((cell_max_depth == neigh) & (dr + dc * 3 > 0))

    pit_depths = cell_max_depth[is_peak]
    area_km2 = 4.0 * valid_frac
    pit_count = int(len(pit_depths))

    return {
        "tile_label": label,
        "center_osgb": [center_e, center_n],
        "bbox_osgb": [e0, n0, e1, n1],
        "valid_land_km2": round(area_km2, 3),
        "closed_pit_count": pit_count,
        "pits_per_km2": round(pit_count / max(area_km2, 0.1), 2),
        "median_pit_depth_m": round(float(np.median(pit_depths)), 2) if pit_count > 0 else 0.0,
        "max_pit_depth_m": round(float(np.max(pit_depths)), 2) if pit_count > 0 else 0.0,
        "deep_quarries_gt_2m": int(np.sum(pit_depths >= 2.0)),
    }, b_len


def main():
    t0 = time.time()
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RNG_SEED)
    http_log = []
    total_bytes = 0

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    # 1. Fetch Kent / North Downs Scheduled Barrows
    barrows = fetch_corridor_barrows(session, http_log)
    total_bytes += fetch_barrow_elevations(session, barrows)

    # 2. Fetch Natural England Ancient Woodland Inventory polygons
    polygons, awi_bytes = fetch_awi_polygons_osgb(session, http_log)
    total_bytes += awi_bytes

    if not polygons:
        summary = {
            "study": "VeritasX Rank 3 — North Downs Ancient Woodland & Chalk-Pit Survival Filter",
            "verdict": "NO-GO / KILL_AWI_ENDPOINT",
            "error": "Natural England AWI FeatureServer returned 0 polygons; inspect http_diagnostics.",
            "http_diagnostics": http_log,
        }
        SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("KILL_AWI_ENDPOINT: wrote diagnostics.")
        return

    # 3. Point-in-polygon audit on Scheduled Barrows (exact interior AND +35m woodland-margin check)
    for b in barrows:
        b["inside_awi_exact"] = point_in_awi(b["easting"], b["northing"], polygons, buffer_m=0.0)
        b["inside_awi_or_35m_edge"] = point_in_awi(b["easting"], b["northing"], polygons, buffer_m=35.0)

    barrow_elevs = [b["elevation_m"] for b in barrows if b.get("elevation_m") is not None]
    z_lo = float(np.percentile(barrow_elevs, 5)) if len(barrow_elevs) >= 5 else 35.0
    z_hi = float(np.percentile(barrow_elevs, 95)) if len(barrow_elevs) >= 5 else 220.0
    z_lo = min(z_lo, 40.0)
    z_hi = max(z_hi, 210.0)

    # 4. Elevation-matched background land & AWI fraction
    grid_samples, grid_bytes = sample_corridor_elevation_grid(session, polygons, http_log)
    total_bytes += grid_bytes

    corridor_box_km2 = ((CORRIDOR_E1 - CORRIDOR_E0) * (CORRIDOR_N1 - CORRIDOR_N0)) / 1e6
    awi_shoelace_km2 = clip_polygon_area_in_corridor(polygons) / 1e6

    land_samples = [s for s in grid_samples if s["z"] > 1.5]
    band_samples = [s for s in land_samples if z_lo <= s["z"] <= z_hi]

    land_frac_of_box = (len(land_samples) / len(grid_samples)) if grid_samples else 0.85
    est_land_km2 = corridor_box_km2 * land_frac_of_box
    awi_share_overall = min(0.45, awi_shoelace_km2 / max(est_land_km2, 1.0))

    if len(band_samples) >= 25:
        grid_awi_band = sum(1 for s in band_samples if s["in_awi"]) / len(band_samples)
        grid_awi_all = max(1e-3, sum(1 for s in land_samples if s["in_awi"]) / max(len(land_samples), 1))
        upland_enrichment = np.clip(grid_awi_band / grid_awi_all, 0.7, 2.2) if grid_awi_band > 0 else 1.15
        p_awi_elev_matched = float(np.clip(awi_share_overall * upland_enrichment, 0.02, 0.45))
    else:
        p_awi_elev_matched = float(np.clip(awi_share_overall, 0.02, 0.45))

    band_land_frac = (len(band_samples) / max(len(land_samples), 1)) if land_samples else 0.65
    elev_band_total_km2 = est_land_km2 * band_land_frac
    elev_band_awi_km2 = elev_band_total_km2 * p_awi_elev_matched
    elev_band_non_awi_km2 = max(1.0, elev_band_total_km2 - elev_band_awi_km2)

    n_barrows = len(barrows)
    k_in_awi = sum(1 for b in barrows if b["inside_awi_exact"])
    k_in_awi_edge = sum(1 for b in barrows if b["inside_awi_or_35m_edge"])
    k_out_awi = n_barrows - k_in_awi

    dens_in_awi = k_in_awi / max(elev_band_awi_km2, 0.1)
    dens_out_awi = k_out_awi / max(elev_band_non_awi_km2, 0.1)
    if k_out_awi > 0 and k_in_awi > 0:
        odds_ratio = (k_in_awi / elev_band_awi_km2) / (k_out_awi / elev_band_non_awi_km2)
    else:
        odds_ratio = ((k_in_awi + 0.5) / elev_band_awi_km2) / ((k_out_awi + 0.5) / elev_band_non_awi_km2)

    # 1,000 Monte Carlo realisations under elevation-matched null p_awi_elev_matched
    mc_counts = rng.binomial(n=n_barrows, p=p_awi_elev_matched, size=N_MC_SIMS)
    mc_p_val = float((1 + np.sum(mc_counts >= k_in_awi)) / (N_MC_SIMS + 1))

    # Implied "missing barrows" calculation if non-AWI downland originally held the same barrow density as AWI islands
    implied_total_if_awi_density = dens_in_awi * elev_band_total_km2
    implied_obliterated_or_unscheduled = max(0.0, implied_total_if_awi_density - n_barrows)

    # 5. Quick 1m DTM chalk/marl pit sink comparison on two 2km x 2km North Downs tiles:
    # Tile A: Chilham / Julliberrie's Grave Stour downland spur (E=607740, N=153240)
    # Tile B: Open arable North Downs chalk plateau between Medway & Stour (Throwley / Doddington arable downs, E=595500, N=155500)
    tile_a, b1 = detect_chalk_pits_1m(
        session, "Chilham_Julliberries_Grave_TR0753", 607740, 153240, http_log
    )
    total_bytes += b1
    tile_b, b2 = detect_chalk_pits_1m(
        session, "North_Downs_Arable_Chalk_Plateau_TQ9555", 595500, 155500, http_log
    )
    total_bytes += b2

    if odds_ratio >= 1.5 and mc_p_val <= 0.05:
        verdict = "GO / STRONG_ANCIENT_WOODLAND_SURVIVAL_FILTER"
    else:
        verdict = "CLEAN_NEGATIVE / NO_WOODLAND_SURVIVAL_EXCESS"

    stour_controls = [b for b in barrows if b["reference"] in ("1013000", "1013071", "1012523", "1005109")]

    summary = {
        "study": "VeritasX Rank 3 — North Downs Ancient Woodland & Chalk-Pit Survival Filter",
        "verdict": verdict,
        "corridor_definition_osgb": {
            "easting_range": [CORRIDOR_E0, CORRIDOR_E1],
            "northing_range": [CORRIDOR_N0, CORRIDOR_N1],
            "elevation_band_m_od": [round(z_lo, 1), round(z_hi, 1)],
            "estimated_land_km2": round(est_land_km2, 1),
            "awi_polygon_count": len(polygons),
            "awi_shoelace_area_km2": round(awi_shoelace_km2, 2),
            "elevation_band_total_km2": round(elev_band_total_km2, 1),
            "elevation_band_awi_km2": round(elev_band_awi_km2, 2),
            "elevation_band_awi_share": round(p_awi_elev_matched, 4),
        },
        "survival_filter_statistics": {
            "n_scheduled_barrows_in_corridor": n_barrows,
            "inside_awi_exact_count": k_in_awi,
            "inside_awi_or_35m_wood_edge_count": k_in_awi_edge,
            "outside_awi_count": k_out_awi,
            "density_inside_awi_per_10km2": round(dens_in_awi * 10.0, 3),
            "density_outside_awi_per_10km2": round(dens_out_awi * 10.0, 3),
            "density_rate_ratio_in_vs_out": round(odds_ratio, 2),
            "mc_expected_inside_awi_mean": round(float(np.mean(mc_counts)), 2),
            "mc_null_p95_inside_awi": round(float(np.percentile(mc_counts, 95)), 2),
            "mc_one_sided_p_value": round(mc_p_val, 5),
            "implied_corridor_barrows_at_awi_survival_rate": round(implied_total_if_awi_density, 1),
            "implied_ploughed_or_unscheduled_deficit": round(implied_obliterated_or_unscheduled, 1),
        },
        "positive_controls_stour_and_medway": stour_controls,
        "lidar_1m_chalk_pit_comparison": {
            "tile_a_julliberries_stour": tile_a,
            "tile_b_arable_north_downs": tile_b,
        },
        "all_corridor_barrows": barrows,
        "network_budget_megabytes": round(total_bytes / (1024 * 1024), 2),
        "runtime_seconds": round(time.time() - t0, 2),
        "http_diagnostics": http_log[:18],
        "what_this_cannot_prove": [
            "High scheduled barrow density inside Ancient Woodland reflects both physical earthwork protection from ploughing AND Historic England scheduling bias toward visible mounds over ploughed-out cropmarks.",
            "Closed depressions on 1 m LiDAR include post-medieval chalk marl pits, quarry hollows, and occasional bomb craters or solution dolines without excavation dating.",
        ],
    }

    SUMMARY_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Verdict: {verdict}")
    print(
        f"Corridor barrows: {n_barrows} | Inside AWI: {k_in_awi} ({k_in_awi_edge} incl. 35m edge) "
        f"vs null expected {np.mean(mc_counts):.2f} | Rate ratio: {odds_ratio:.2f}x (p={mc_p_val:.4f})"
    )
    print(
        f"1m LiDAR closed pits: Chilham={tile_a.get('closed_pit_count')} ({tile_a.get('pits_per_km2')}/km2) vs "
        f"Arable Downs={tile_b.get('closed_pit_count')} ({tile_b.get('pits_per_km2')}/km2)"
    )
    print(f"Network streamed: {total_bytes/(1024*1024):.2f} MB | Saved -> {SUMMARY_PATH}")


if __name__ == "__main__":
    main()
