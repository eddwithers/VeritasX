#!/usr/bin/env python3
"""Render publication-grade 2-panel VeritasX CLIWOC 2.1 Atlas (SVG -> Chrome PNG)."""
import json, math, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "atlas_data.json").read_text(encoding="utf-8"))
LAND = json.loads((ROOT / "ne_110m_land.geojson").read_text(encoding="utf-8"))

OUT_SVG = ROOT / "cliwoc_ghost_currents_atlas.svg"
OUT_PNG = ROOT / "cliwoc_ghost_currents_atlas.png"

W, H = 1600, 1120

# Panel A: World map (Atlantic + Indian + Southern Ocean crop: lon -85..+125, lat -58..+62)
MX, MY, MW, MH = 60, 128, 1480, 560
LON0, LON1 = -88.0, 130.0
LAT0, LAT1 = -58.0, 62.0

def proj(lon, lat):
    x = MX + (lon - LON0) / (LON1 - LON0) * MW
    y = MY + (LAT1 - lat) / (LAT1 - LAT0) * MH
    return x, y

def land_paths():
    out = []
    for feat in LAND["features"]:
        geom = feat["geometry"]
        polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        for poly in polys:
            for ring in poly[:1]:
                pts = []
                prev_lon = None
                for lon, lat in ring:
                    if lon < LON0 - 10 or lon > LON1 + 10:
                        if not pts:
                            continue
                    # clamp softly to map box via clipPath
                    if prev_lon is not None and abs(lon - prev_lon) > 180:
                        if len(pts) > 2:
                            out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
                        pts = []
                    x, y = proj(lon, lat)
                    pts.append((x, y))
                    prev_lon = lon
                if len(pts) > 2:
                    out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return out

def arrow_color(u):
    # Blue = westward current (u < 0), Warm amber/vermilion = eastward current (u > 0)
    if u <= -4.5: return "#0b5ea8"
    if u <= -1.5: return "#2c82c9"
    if u < 1.0:   return "#6b7c8f"
    if u < 3.0:   return "#d46a2c"
    return "#b83a14"

def svg_arrow(x, y, dx, dy, color, sw=2.3, head=6.8, op=0.92):
    ang = math.atan2(dy, dx)
    x2, y2 = x + dx, y + dy
    lx = x2 - head * math.cos(ang - 0.48)
    ly = y2 - head * math.sin(ang - 0.48)
    rx = x2 - head * math.cos(ang + 0.48)
    ry = y2 - head * math.sin(ang + 0.48)
    return (
        f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
        f'stroke="{color}" stroke-width="{sw:.1f}" stroke-linecap="round" opacity="{op}"/>'
        f'<polygon points="{x2:.1f},{y2:.1f} {lx:.1f},{ly:.1f} {rx:.1f},{ry:.1f}" '
        f'fill="{color}" opacity="{op}"/>'
    )

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def build_svg():
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<defs>',
        f'  <clipPath id="mapClip"><rect x="{MX}" y="{MY}" width="{MW}" height="{MH}"/></clipPath>',
        '  <linearGradient id="oceanGrad" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#f2f6f9"/>',
        '    <stop offset="50%" stop-color="#e8eff5"/>',
        '    <stop offset="100%" stop-color="#e1eaf2"/>',
        '  </linearGradient>',
        '</defs>',
        f'<rect width="{W}" height="{H}" fill="#fbfaf7"/>',
        # Header
        '<text x="60" y="54" font-family="Georgia, \'Times New Roman\', serif" font-size="30" font-weight="700" fill="#182026">What 200-Year-Old Ships Felt Beneath Their Keels</text>',
        '<text x="60" y="84" font-family="-apple-system, BlinkMacSystemFont, \'Helvetica Neue\', sans-serif" font-size="14.5" fill="#4b5863">CLIWOC 2.1 (287,116 logbook rows, 1662–1855) · Top: ocean currents recovered from dead-reckoning drift alone (zero CurrentSpeed column) · Bottom: the collapse to Greenwich</text>',
        '<line x1="60" y1="100" x2="1540" y2="100" stroke="#cfd6dc" stroke-width="1"/>',

        # Panel A label
        '<text x="60" y="119" font-family="-apple-system, sans-serif" font-size="12.5" font-weight="700" letter-spacing="0.8" fill="#1c2730">A. ATLANTIC &amp; INDIAN OCEANS — TWO-WAY UNBIASED DRIFT (10°×10° CELLS WITH BOTH E- &amp; W-BOUND SHIPS; 15,287 DAILY STEPS, 96.5% DUTCH, 1820–1855)</text>',
        f'<rect x="{MX}" y="{MY}" width="{MW}" height="{MH}" fill="url(#oceanGrad)" stroke="#c2ccd4" stroke-width="1"/>',
    ]

    # Graticule
    for lon in range(-80, 140, 20):
        x, _ = proj(lon, 0)
        parts.append(f'<line x1="{x:.1f}" y1="{MY}" x2="{x:.1f}" y2="{MY+MH}" stroke="#cfd9e1" stroke-width="0.7" stroke-dasharray="2,4"/>')
        lbl = f"{abs(lon)}°{'W' if lon < 0 else ('E' if lon > 0 else '')}"
        parts.append(f'<text x="{x:.1f}" y="{MY+MH+16}" text-anchor="middle" font-family="-apple-system, sans-serif" font-size="10.5" fill="#687682">{lbl}</text>')
    for lat in range(-40, 61, 20):
        _, y = proj(0, lat)
        sw = "1.1" if lat == 0 else "0.7"
        col = "#9ab0c0" if lat == 0 else "#cfd9e1"
        dash = "" if lat == 0 else ' stroke-dasharray="2,4"'
        parts.append(f'<line x1="{MX}" y1="{y:.1f}" x2="{MX+MW}" y2="{y:.1f}" stroke="{col}" stroke-width="{sw}"{dash}/>')
        lbl = f"{abs(lat)}°{'S' if lat < 0 else ('N' if lat > 0 else ' Eq')}"
        parts.append(f'<text x="{MX-8}" y="{y+3.5:.1f}" text-anchor="end" font-family="-apple-system, sans-serif" font-size="10.5" fill="#687682">{lbl}</text>')

    # Land
    parts.append('<g clip-path="url(#mapClip)">')
    for d in land_paths():
        parts.append(f'<path d="{d}" fill="#dedad0" stroke="#b9b2a3" stroke-width="0.7"/>')

    # Faint raw 5°x5° background vectors (context where only one sailing direction exists — e.g. Roaring Forties!)
    SCALE = 4.6  # px per nm/day
    for g in DATA["grid_5deg_raw"]:
        if g["n"] < 35:
            continue
        x, y = proj(g["lon"], g["lat"])
        if not (MX <= x <= MX + MW and MY <= y <= MY + MH):
            continue
        u, v = g["u_raw_mean"], g["v_raw_mean"]
        mag = math.hypot(u, v)
        if mag < 0.8:
            continue
        L = min(mag, 10.0) * 3.0
        dx, dy = (u / mag) * L, -(v / mag) * L
        parts.append(svg_arrow(x, y, dx, dy, "#97a6b2", sw=1.1, head=3.6, op=0.38))

    # HERO arrows: strictly two-way unbiased 10°x10° cells (BOTH eastbound AND westbound >= 10 days!)
    for c in DATA["twoway_10deg"]:
        x, y = proj(c["lon"], c["lat"])
        if not (MX <= x <= MX + MW and MY <= y <= MY + MH):
            continue
        u, v = c["u_mid"], c["v_mid"]
        mag = math.hypot(u, v)
        if mag < 0.35:
            continue
        L = min(mag, 9.5) * SCALE
        dx, dy = (u / mag) * L, -(v / mag) * L
        col = arrow_color(u)
        sw = 2.1 + min((c["n_e"] + c["n_w"]) / 180.0, 2.0)
        head = 6.5 + min((c["n_e"] + c["n_w"]) / 240.0, 3.0)
        parts.append(svg_arrow(x, y, dx, dy, col, sw=sw, head=head, op=0.95))
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#182026" opacity="0.55"/>')

    # Clean basin callout boxes (exact verified numbers!)
    callouts = [
        (-42, 13,  "North Equatorial (Atl)", "E-bnd −4.6 | W-bnd −6.3", "Mid −5.4 ± 0.4 nm/d  (z = −13.4)", "#0b5ea8", "middle"),
        (-16, -13, "South Equatorial (Atl)", "E-bnd −1.6 | W-bnd −8.8", "Mid −5.2 ± 1.3 nm/d  (z = −4.2)",  "#0b5ea8", "middle"),
        (76, -14,  "South Equatorial (Ind)", "E-bnd −5.9 | W-bnd −8.2", "Mid −7.1 ± 0.7 nm/d  (z = −10.7)", "#0b5ea8", "middle"),
        (23, -46,  "Agulhas / Cape",         "E-bnd −1.2 | W-bnd −4.3", "Mid −2.7 ± 0.8 nm/d  (z = −3.3)",  "#0b5ea8", "middle"),
        (-28, 49,  "N Atlantic Westerlies",  "E-bnd +1.3 | W-bnd +1.7", "Mid +1.5 ± 0.5 nm/d  (z = +3.2)",  "#b83a14", "middle"),
        (86, -45,  "Roaring Forties (one-way)", "524 E-bnd only: +3.3 nm/d", "Log-line bias unseparated", "#6b7c8f", "middle"),
    ]
    for lon, lat, title, line1, line2, border_col, anchor in callouts:
        cx, cy = proj(lon, lat)
        bw, bh = 186, 54
        bx, by = cx - bw / 2, cy - bh / 2
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" rx="4" fill="#fbfaf7" fill-opacity="1.0" stroke="{border_col}" stroke-width="1.4"/>')
        parts.append(f'<text x="{cx:.1f}" y="{by+16:.1f}" text-anchor="middle" font-family="-apple-system, sans-serif" font-size="11" font-weight="700" fill="{border_col}">{esc(title)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{by+32:.1f}" text-anchor="middle" font-family="-apple-system, sans-serif" font-size="10" fill="#2b3742">{esc(line1)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{by+46:.1f}" text-anchor="middle" font-family="-apple-system, sans-serif" font-size="10" font-weight="600" fill="#182026">{esc(line2)}</text>')

    parts.append('</g>')

    # Map legend bar (bottom inside right / clean strip below map)
    parts.append('<g transform="translate(60, 714)">')
    parts.append('<text x="0" y="13" font-family="-apple-system, sans-serif" font-size="11" font-weight="700" fill="#2b3742">LEGEND:</text>')
    leg = [
        (68,  "#0b5ea8", "Strong Westward (≤ −4.5 nm/d)"),
        (268, "#2c82c9", "Westward (−4.5 to −1.5)"),
        (440, "#6b7c8f", "Near zero (−1.5 to +1.0)"),
        (612, "#d46a2c", "Eastward (+1.0 to +3.0)"),
        (775, "#b83a14", "Strong Eastward (≥ +3.0 nm/d)"),
        (975, "#97a6b2", "Faint grey: 5°×5° one-way context"),
    ]
    for lx, col, txt in leg:
        parts.append(f'<line x1="{lx}" y1="9" x2="{lx+22}" y2="9" stroke="{col}" stroke-width="3" stroke-linecap="round"/>')
        parts.append(f'<text x="{lx+28}" y="13" font-family="-apple-system, sans-serif" font-size="11" fill="#3f4c57">{esc(txt)}</text>')
    parts.append('<text x="1480" y="13" text-anchor="end" font-family="-apple-system, sans-serif" font-size="11" font-weight="600" fill="#182026">Null 500 perms: 4.50 vs 2.67 ± 0.10 nm/d (z = 18.0σ, 0/500)</text>')
    parts.append('</g>')

    # ── Panel B: Stacked Area Chart — ZeroMeridian Collapse (1720–1855, 287k rows!) ──
    BX, BY, BW, BH = 60, 774, 960, 265
    parts.append('<text x="60" y="762" font-family="-apple-system, sans-serif" font-size="12.5" font-weight="700" letter-spacing="0.8" fill="#1c2730">B. THE COLLAPSE TO GREENWICH — ZERO MERIDIAN SHARE BY 5-YEAR BIN (ALL 287,116 CLIWOC ROWS, 1720–1855)</text>')
    parts.append(f'<rect x="{BX}" y="{BY}" width="{BW}" height="{BH}" fill="#ffffff" stroke="#c8d0d6" stroke-width="1"/>')

    keys = ["Greenwich", "Tenerife", "Paris", "Cadiz", "London", "Lizard", "Other", "Unknown/Empty"]
    colors = {
        "Greenwich": "#1e6e50",
        "Tenerife":  "#d1822e",
        "Paris":     "#5c6fb0",
        "Cadiz":     "#c44536",
        "London":    "#3b8ea5",
        "Lizard":    "#7c6a8d",
        "Other":     "#9ea8b0",
        "Unknown/Empty": "#d5d1c8",
    }
    bins = sorted(int(k) for k in DATA["zm_5yr"].keys() if 1720 <= int(k) <= 1850)
    def bx(yr): return BX + (yr - 1720) / (1850 - 1720) * BW
    def by(frac): return BY + BH - frac * BH

    # Precompute cumulative fractions per bin
    cum = {k: [] for k in keys}
    for yr in bins:
        d = DATA["zm_5yr"][str(yr)]
        tot = max(sum(d.values()), 1)
        acc = 0.0
        for k in keys:
            lo = acc
            hi = acc + d.get(k, 0) / tot
            cum[k].append((yr, lo, hi))
            acc = hi

    for k in keys:
        pts_top = [f"{bx(yr):.1f},{by(hi):.1f}" for yr, lo, hi in cum[k]]
        pts_bot = [f"{bx(yr):.1f},{by(lo):.1f}" for yr, lo, hi in reversed(cum[k])]
        parts.append(f'<polygon points="{" ".join(pts_top + pts_bot)}" fill="{colors[k]}" opacity="0.92"/>')

    # Y ticks & X ticks
    for pct in (0, 25, 50, 75, 100):
        yy = by(pct / 100.0)
        parts.append(f'<line x1="{BX}" y1="{yy:.1f}" x2="{BX+BW}" y2="{yy:.1f}" stroke="#000000" stroke-opacity="0.08" stroke-width="0.8"/>')
        parts.append(f'<text x="{BX-8}" y="{yy+3.5:.1f}" text-anchor="end" font-family="-apple-system, sans-serif" font-size="10.5" fill="#5e6b76">{pct}%</text>')
    for yr in [1720, 1740, 1760, 1780, 1800, 1820, 1840, 1850]:
        xx = bx(yr)
        parts.append(f'<text x="{xx:.1f}" y="{BY+BH+17}" text-anchor="middle" font-family="-apple-system, sans-serif" font-size="10.5" fill="#5e6b76">{yr}</text>')

    # Chronometer milestone markers (Harrison H4 sea trial 1761, pre-1775 vs post-1790 Greenwich share)
    for myr, mlbl, dy in [(1761, "H4 trial", 16), (1775, "4.9% pre-1775", 33), (1790, "78.9% post-1790", 16)]:
        xx = bx(myr)
        parts.append(f'<line x1="{xx:.1f}" y1="{BY}" x2="{xx:.1f}" y2="{BY+BH}" stroke="#182026" stroke-width="1.1" stroke-dasharray="4,3"/>')
        parts.append(f'<text x="{xx+4:.1f}" y="{BY+dy}" font-family="-apple-system, sans-serif" font-size="10" font-weight="700" fill="#182026">{esc(mlbl)}</text>')

    # Legend box right of Panel B: stacked area legend + "What this cannot prove"
    parts.append('<g transform="translate(1048, 774)">')
    parts.append('<text x="0" y="12" font-family="-apple-system, sans-serif" font-size="12" font-weight="700" fill="#182026">ZERO MERIDIANS</text>')
    for i, k in enumerate(keys):
        row_y = 26 + i * 20
        parts.append(f'<rect x="0" y="{row_y-9}" width="12" height="12" rx="2" fill="{colors[k]}"/>')
        parts.append(f'<text x="18" y="{row_y+1}" font-family="-apple-system, sans-serif" font-size="11.5" fill="#2b3742">{esc(k)}</text>')

    # Epistemic boundary box
    parts.append('<rect x="190" y="0" width="302" height="265" rx="5" fill="#f3f1ea" stroke="#c8c2b4" stroke-width="1"/>')
    parts.append('<text x="206" y="24" font-family="-apple-system, sans-serif" font-size="11.5" font-weight="700" fill="#182026">METHOD &amp; WHAT THIS CANNOT PROVE</text>')
    notes = [
        "1. CLIWOC DR is CUMULATIVE (lag-1 r = +0.942),",
        "   so we take consecutive-day Δ(obs − dr) only,",
        "   excluding anchor days, LonInd/LatInd shifts,",
        "   and jumps > 60 nm/day (chronometer resets).",
        "2. Two-way midpoint 0.5 × (E-bound + W-bound)",
        "   cancels chip-log speed error without regression.",
        "3. Paired obs+dr rows are 96.5% Dutch (NL)",
        "   and 84.7% post-1820 — NOT 1750s British logs.",
        "4. Roaring Forties (524 E-bound only) cannot",
        "   separate log-line bias from the ACC.",
        "5. Gulf Stream (+0.4 ± 1.1 nm/d) is under-sampled",
        "   by these Dutch trade routes. Automated checks",
        "   are never human peer review.",
    ]
    for i, line in enumerate(notes):
        parts.append(f'<text x="206" y="{46 + i*16.5:.1f}" font-family="-apple-system, sans-serif" font-size="10.8" fill="#3b454d">{esc(line)}</text>')
    parts.append('</g>')

    # Footer
    parts.append('<line x1="60" y1="1076" x2="1540" y2="1076" stroke="#cfd6dc" stroke-width="1"/>')
    parts.append('<text x="60" y="1096" font-family="-apple-system, sans-serif" font-size="11" fill="#5e6b76">Source: CLIWOC 2.1 (SHA-256 b337420f…, 287,116 rows) · Coastlines: Natural Earth 110m (Public Domain) · VeritasX / Edd Withers (with AI research assistance) · 22 Dec 2026</text>')
    parts.append('<text x="1540" y="1096" text-anchor="end" font-family="-apple-system, sans-serif" font-size="11" fill="#5e6b76">github.com/eddwithers/VeritasX</text>')
    parts.append('</svg>')

    OUT_SVG.write_text("\n".join(parts), encoding="utf-8")
    print(f"Wrote {OUT_SVG} ({OUT_SVG.stat().st_size:,} bytes)")

    # Render PNG via headless Chrome
    chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    subprocess.run([
        chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        f"--window-size={W},{H}", "--force-device-scale-factor=1.5",
        f"--screenshot={OUT_PNG}", f"file://{OUT_SVG}"
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"Wrote {OUT_PNG} ({OUT_PNG.stat().st_size:,} bytes)")

if __name__ == "__main__":
    build_svg()
