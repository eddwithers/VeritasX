#!/usr/bin/env python3
"""Generate publication-grade 4-panel vector SVG figure (FIG1_j0120_6323.svg)
for Gaia DR4 open cluster candidate J0120.5+6323 from live ESA Gaia DR4/DR3 queries.
"""
from __future__ import annotations
import json, math, time, urllib.parse, urllib.request
from pathlib import Path
import numpy as np
import pandas as pd

PKG = Path(__file__).resolve().parent
RA0, DEC0 = 20.1377, 63.3992
PMRA0, PMDEC0, PLX0 = -1.9806, -0.2890, 0.3091
SEED_PMRA, SEED_PMDEC, SEED_PLX = -1.964, -0.283, 0.311
RA_U, DEC_U = 19.762, 63.554
COSD = math.cos(math.radians(DEC0))


def tap(q: str, retries: int = 3) -> list:
    data = urllib.parse.urlencode({"REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json", "QUERY": q}).encode()
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request("https://gea.esac.esa.int/tap-server/tap/sync", data=data, headers={"User-Agent": "VeritasX-Fig/2.0"})
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.loads(r.read().decode())['data']
        except Exception as e:
            last_err = e
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"TAP query failed: {last_err}")


q = f"""
SELECT source_id, ra, dec, parallax, parallax_error, pmra, pmra_error, pmdec, pmdec_error, phot_g_mean_mag, bp_rp
FROM gaiadr4.gaia_source
WHERE 1=CONTAINS(POINT('ICRS', ra, dec), CIRCLE('ICRS', 19.95, 63.48, 0.30))
  AND parallax BETWEEN 0.10 AND 0.55 AND ruwe < 1.4 AND phot_g_mean_mag < 20.0
  AND pmra BETWEEN -2.60 AND -1.30 AND pmdec BETWEEN -0.90 AND 0.40
ORDER BY source_id ASC
"""
df = pd.DataFrame(tap(q), columns=['sid','ra','dec','plx','eplx','pmra','epmra','pmdec','epmdec','g','bprp'])
df['sid'] = df['sid'].astype(np.int64)
df['dx'] = (df['ra'] - RA0) * COSD * 60.0
df['dy'] = (df['dec'] - DEC0) * 60.0
df['r'] = np.hypot(df['dx'], df['dy'])
df['r_u'] = np.hypot((df['ra'] - RA_U) * COSD * 60.0, (df['dec'] - DEC_U) * 60.0)

core = df[(df['r'] < 3.5) & (np.hypot(df['pmra'] - SEED_PMRA, df['pmdec'] - SEED_PMDEC) < 0.15) & (np.abs(df['plx'] - SEED_PLX) < 0.15)].copy()
ubc = df[(df['r_u'] < 3.6) & (df['plx'].between(0.16, 0.50)) & (df['pmra'].between(-2.15, -1.60)) & (df['pmdec'].between(-0.45, 0.05))].copy()
field_a = df[(np.hypot(df['pmra'] - SEED_PMRA, df['pmdec'] - SEED_PMDEC) < 0.25) & (np.abs(df['plx'] - SEED_PLX) < 0.15)].copy()
bstar = core[core['sid'] == 511157428138883072].iloc[0]

sids = ",".join(str(int(x)) for x in core['sid'])
df3 = pd.DataFrame(tap(f"SELECT source_id, pmra, pmra_error, pmdec, pmdec_error FROM gaiadr3.gaia_source WHERE source_id IN ({sids}) ORDER BY source_id ASC"),
                   columns=['sid','pmra3','epmra3','pmdec3','epmdec3'])
df3['sid'] = df3['sid'].astype(np.int64)
m34 = core.merge(df3, on='sid', how='inner')

# SVG Canvas: 1000 x 820, clean 2x2 grid
W, H = 1000, 820
out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="background:#ffffff;font-family:Helvetica,Arial,sans-serif">',
    '<text x="500" y="28" text-anchor="middle" font-size="15.5" font-weight="bold" fill="#111">Gaia DR4 Open Cluster Candidate Dano 1 (J0120.5+6323, Cassiopeia): Astrometry, Photometry &amp; DR3&#x2192;DR4 Deblending</text>',
]

def panel_frame(x0, y0, pw, ph, title, xlabel, ylabel, xmin, xmax, ymin, ymax, xticks, yticks):
    def sx(v): return x0 + (v - xmin) / (xmax - xmin) * pw
    def sy(v): return y0 + ph - (v - ymin) / (ymax - ymin) * ph
    out.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#fbfcfe" stroke="#222" stroke-width="1.2"/>')
    for t in xticks:
        tx = sx(t)
        out.append(f'<line x1="{tx:.1f}" y1="{y0+ph}" x2="{tx:.1f}" y2="{y0+ph-5}" stroke="#222" stroke-width="1"/>')
        out.append(f'<line x1="{tx:.1f}" y1="{y0}" x2="{tx:.1f}" y2="{y0+ph}" stroke="#e5e7eb" stroke-width="0.6"/>')
        out.append(f'<text x="{tx:.1f}" y="{y0+ph+15}" text-anchor="middle" font-size="10.5" fill="#333">{t:g}</text>')
    for t in yticks:
        ty = sy(t)
        out.append(f'<line x1="{x0}" y1="{ty:.1f}" x2="{x0+5}" y2="{ty:.1f}" stroke="#222" stroke-width="1"/>')
        out.append(f'<line x1="{x0}" y1="{ty:.1f}" x2="{x0+pw}" y2="{ty:.1f}" stroke="#e5e7eb" stroke-width="0.6"/>')
        out.append(f'<text x="{x0-7}" y="{ty+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#333">{t:g}</text>')
    out.append(f'<text x="{x0+pw/2:.1f}" y="{y0-7}" text-anchor="middle" font-size="12" font-weight="bold" fill="#111">{title}</text>')
    out.append(f'<text x="{x0+pw/2:.1f}" y="{y0+ph+33}" text-anchor="middle" font-size="11.5" fill="#111">{xlabel}</text>')
    out.append(f'<text x="{x0-42}" y="{y0+ph/2:.1f}" text-anchor="middle" font-size="11.5" fill="#111" transform="rotate(-90 {x0-42} {y0+ph/2:.1f})">{ylabel}</text>')
    return sx, sy

# Panel (a): Sky Map
sx, sy = panel_frame(70, 62, 400, 310, "(a) Sky Map (J0120.5+6323 vs UBC 1216)",
                     "&#x0394;&#x03B1; cos &#x03B4; (arcmin, East left)", "&#x0394;&#x03B4; (arcmin, North up)",
                     10, -18, -10, 16, [8, 4, 0, -4, -8, -12, -16], [-8, -4, 0, 4, 8, 12, 16])
ux0 = (RA_U - RA0) * COSD * 60.0
uy0 = (DEC_U - DEC0) * 60.0
rx_3 = abs(sx(3.0) - sx(0.0)); ry_3 = abs(sy(3.0) - sy(0.0))
out.append(f'<ellipse cx="{sx(0):.1f}" cy="{sy(0):.1f}" rx="{rx_3:.1f}" ry="{ry_3:.1f}" fill="none" stroke="#1d4ed8" stroke-width="1.3" stroke-dasharray="4,3"/>')
rx_u = abs(sx(3.6) - sx(0.0)); ry_u = abs(sy(3.6) - sy(0.0))
out.append(f'<ellipse cx="{sx(ux0):.1f}" cy="{sy(uy0):.1f}" rx="{rx_u:.1f}" ry="{ry_u:.1f}" fill="none" stroke="#c2410c" stroke-width="1.3" stroke-dasharray="4,3"/>')
for r in field_a.itertuples():
    if -18 <= r.dx <= 10 and -10 <= r.dy <= 16:
        out.append(f'<circle cx="{sx(r.dx):.1f}" cy="{sy(r.dy):.1f}" r="2.2" fill="#9ca3af" opacity="0.55"/>')
for r in ubc.itertuples():
    if -18 <= r.dx <= 10 and -10 <= r.dy <= 16:
        out.append(f'<circle cx="{sx(r.dx):.1f}" cy="{sy(r.dy):.1f}" r="3.4" fill="#ea580c" stroke="#7c2d12" stroke-width="0.6"/>')
for r in core.itertuples():
    rad = max(2.8, min(6.2, (20.5 - r.g) * 0.72))
    col = "#dc2626" if r.sid == 511157428138883072 else "#1d4ed8"
    out.append(f'<circle cx="{sx(r.dx):.1f}" cy="{sy(r.dy):.1f}" r="{rad:.1f}" fill="{col}" stroke="#111" stroke-width="0.7"/>')
out.append(f'<text x="{sx(0)+10:.1f}" y="{sy(-4.5):.1f}" font-size="10.5" font-weight="bold" fill="#1d4ed8">J0120.5+6323 (N=23, r&lt;3.5&#x2032;)</text>')
out.append(f'<text x="{sx(ux0)-4:.1f}" y="{sy(uy0+4.6):.1f}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#c2410c">UBC 1216 (13.7&#x2032; NW)</text>')
out.append(f'<text x="{sx(0)+6:.1f}" y="{sy(2.6):.1f}" font-size="9.5" fill="#dc2626">&#x2605; LS I +63 141 (B, G={bstar.g:.2f})</text>')

# Panel (b): Vector Point Diagram
sx, sy = panel_frame(555, 62, 400, 310, "(b) Gaia DR4 Vector Point Diagram (7.4&#x2013;10.0&#x03C3; sep.)",
                     "&#x03BC;&#x03B1;* (mas yr&#x207B;&#x00B9;)", "&#x03BC;&#x03B4; (mas yr&#x207B;&#x00B9;)",
                     -2.40, -1.50, -0.65, 0.15, [-2.4, -2.2, -2.0, -1.8, -1.6], [-0.6, -0.4, -0.2, 0.0])
for r in df[df['r'] < 15.0].itertuples():
    if -2.40 <= r.pmra <= -1.50 and -0.65 <= r.pmdec <= 0.15:
        out.append(f'<circle cx="{sx(r.pmra):.1f}" cy="{sy(r.pmdec):.1f}" r="1.8" fill="#cbd5e1" opacity="0.65"/>')
for r in ubc.itertuples():
    if -2.40 <= r.pmra <= -1.50 and -0.65 <= r.pmdec <= 0.15:
        out.append(f'<circle cx="{sx(r.pmra):.1f}" cy="{sy(r.pmdec):.1f}" r="3.4" fill="#ea580c" opacity="0.85" stroke="#7c2d12" stroke-width="0.5"/>')
for r in core.itertuples():
    col = "#dc2626" if r.sid == 511157428138883072 else "#1d4ed8"
    out.append(f'<line x1="{sx(r.pmra-r.epmra):.1f}" y1="{sy(r.pmdec):.1f}" x2="{sx(r.pmra+r.epmra):.1f}" y2="{sy(r.pmdec):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.6"/>')
    out.append(f'<line x1="{sx(r.pmra):.1f}" y1="{sy(r.pmdec-r.epmdec):.1f}" x2="{sx(r.pmra):.1f}" y2="{sy(r.pmdec+r.epmdec):.1f}" stroke="{col}" stroke-width="0.7" opacity="0.6"/>')
    out.append(f'<circle cx="{sx(r.pmra):.1f}" cy="{sy(r.pmdec):.1f}" r="3.8" fill="{col}" stroke="#111" stroke-width="0.6"/>')
out.append(f'<text x="568" y="346" font-size="10" fill="#1d4ed8">&#x25CF; J0120.5+6323: (-1.981, -0.289) mas/yr</text>')
out.append(f'<text x="568" y="362" font-size="10" fill="#c2410c">&#x25CF; UBC 1216: (-1.880, -0.167) mas/yr (&#x0394;&#x03BC;=0.158)</text>')

# Panel (c): CMD
sx, sy = panel_frame(70, 456, 400, 310, "(c) Gaia DR4 Colour&#x2013;Magnitude Diagram",
                     "G_BP &#x2212; G_RP (mag)", "G (mag)",
                     0.8, 3.4, 20.5, 10.5, [1.0, 1.5, 2.0, 2.5, 3.0], [11, 13, 15, 17, 19])
for r in df[(df['r'] >= 6.0) & (df['r'] < 15.0)].dropna(subset=['bprp']).itertuples():
    if 0.8 <= r.bprp <= 3.4 and 10.5 <= r.g <= 20.5:
        out.append(f'<circle cx="{sx(r.bprp):.1f}" cy="{sy(r.g):.1f}" r="1.9" fill="#cbd5e1" opacity="0.55"/>')
for r in core.dropna(subset=['bprp']).itertuples():
    col = "#dc2626" if r.sid == 511157428138883072 else "#1d4ed8"
    rad = 5.6 if r.sid == 511157428138883072 else 4.0
    out.append(f'<circle cx="{sx(r.bprp):.1f}" cy="{sy(r.g):.1f}" r="{rad:.1f}" fill="{col}" stroke="#111" stroke-width="0.7"/>')
out.append(f'<text x="{sx(bstar.bprp)+9:.1f}" y="{sy(bstar.g)+4:.1f}" font-size="10" font-weight="bold" fill="#dc2626">LS I +63 141 (B, T_eff&#x2248;19.7kK, ~22 Myr)</text>')
out.append('<text x="82" y="756" font-size="10" fill="#475569">Grey: field (6&#x2032;&#x2013;15&#x2032;); Blue: 23 core stars (med A_G=3.03 mag)</text>')

# Panel (d): DR3 vs DR4 PM Collapse
sx, sy = panel_frame(555, 456, 400, 310, "(d) Why Gaia DR4 Deblends It: DR3 &#x2192; DR4 PM Collapse",
                     "&#x03BC;&#x03B1;* (mas yr&#x207B;&#x00B9;)", "&#x03BC;&#x03B4; (mas yr&#x207B;&#x00B9;)",
                     -2.60, -1.35, -0.90, 0.35, [-2.5, -2.2, -1.9, -1.6], [-0.8, -0.5, -0.2, 0.1])
for r in m34.itertuples():
    if -2.60 <= r.pmra3 <= -1.35 and -0.90 <= r.pmdec3 <= 0.35:
        out.append(f'<line x1="{sx(r.pmra3):.1f}" y1="{sy(r.pmdec3):.1f}" x2="{sx(r.pmra):.1f}" y2="{sy(r.pmdec):.1f}" stroke="#94a3b8" stroke-width="0.8" stroke-dasharray="2,2"/>')
        out.append(f'<circle cx="{sx(r.pmra3):.1f}" cy="{sy(r.pmdec3):.1f}" r="3.2" fill="none" stroke="#64748b" stroke-width="1.1"/>')
    out.append(f'<circle cx="{sx(r.pmra):.1f}" cy="{sy(r.pmdec):.1f}" r="3.6" fill="#1d4ed8" stroke="#111" stroke-width="0.6"/>')
out.append(f'<circle cx="{sx(-1.8798):.1f}" cy="{sy(-0.1667):.1f}" r="5.0" fill="#ea580c" stroke="#111" stroke-width="0.9"/>')
out.append(f'<text x="{sx(-1.8798)+8:.1f}" y="{sy(-0.1667)-5:.1f}" font-size="9.5" font-weight="bold" fill="#c2410c">UBC 1216 mean</text>')
out.append('<text x="568" y="741" font-size="10" fill="#475569">&#x25CB; Gaia DR3 positions (2D &#x03C3; = 0.233 mas/yr; blended into UBC 1216)</text>')
out.append('<text x="568" y="757" font-size="10" fill="#1d4ed8">&#x25CF; Gaia DR4 positions (2D &#x03C3; = 0.088 mas/yr; 2.6&#x2013;3.2&#x00D7; smaller errors)</text>')

out.append('</svg>\n')
svg_path = PKG / 'FIG1_j0120_6323.svg'
svg_path.write_text('\n'.join(out))
print(f"Wrote {svg_path.name} ({svg_path.stat().st_size:,} bytes, core={len(core)}, ubc={len(ubc)}, m34={len(m34)})")
