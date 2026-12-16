#!/usr/bin/env python3
"""Generate byte-deterministic 2-panel vector SVG figure (FIG1_knoedler_provenance.svg)
from bundled verified_linkages.csv (no external network required).
"""
from __future__ import annotations
import csv
from pathlib import Path

PKG = Path(__file__).resolve().parent
rows = list(csv.DictReader((PKG / 'verified_linkages.csv').open(encoding='utf-8')))

W, H = 1000, 535
out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="background:#ffffff;font-family:Helvetica,Arial,sans-serif">',
    '<text x="500" y="28" text-anchor="middle" font-size="15.5" font-weight="bold" fill="#111">Getty Knoedler Stock Books (1848&#x2013;1971) &#x00D7; NGA &amp; Met: Verified Bridge (NGA 1963.1.1) &amp; 40 Unlinked Linkages</text>',
]

# Panel (a): Provenance Timeline of Alphonse Legros, Hampstead Heath (NGA 1963.1.1)
out.append('<text x="500" y="54" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1e293b">(a) Primary-Ink-Verified Missing Provenance Bridge: Alphonse Legros, "Hampstead Heath" (NGA 1963.1.1, 40.4 &#x00D7; 61.1 cm)</text>')
out.append('<rect x="36" y="64" width="928" height="172" rx="6" fill="#f8fafc" stroke="#334155" stroke-width="1.1"/>')

# Timeline spine
y_line = 142
out.append(f'<line x1="88" y1="{y_line}" x2="912" y2="{y_line}" stroke="#94a3b8" stroke-width="2.2"/>')
# Highlight bridged 1933 -> 1941 -> 1963 gap
out.append(f'<line x1="255" y1="{y_line}" x2="735" y2="{y_line}" stroke="#dc2626" stroke-width="3.2" stroke-dasharray="6,4"/>')
out.append('<rect x="372" y="75" width="356" height="44" rx="5" fill="#fef2f2" stroke="#dc2626" stroke-width="1.2"/>')
out.append('<text x="550" y="93" text-anchor="middle" font-size="11" font-weight="bold" fill="#b91c1c">NEWLY BRIDGED 8-YEAR GAP (Getty K-29203 / Stock #A2434)</text>')
out.append('<text x="550" y="109" text-anchor="middle" font-size="10" fill="#7f1d1d">Stock Book 8, p. 217, r. 3 (24 &#x00D7; 16 in. = &#x0394;0.24 cm from NGA; Paid $110)</text>')

nodes = [
    (112, '#334155', 'pre-1933', 'Carroll Galleries', 'London (NGA known)'),
    (268, '#334155', '10&#x2013;11 May 1933', 'AAA&#x2013;Anderson Sale', 'New York, lot 137 (NGA)'),
    (465, '#dc2626', '21 Nov 1941', 'Parke-Bernet &#x2192; Knoedler', 'Bought $100 (omitted by NGA)'),
    (655, '#dc2626', 'Nov 1941', 'Knoedler &#x2192; Geo. M. Adams', 'Sold $110, f. 316 (omitted)'),
    (868, '#1d4ed8', '1963', 'Bequest to NGA', 'Acc. 1963.1.1 (obj. 46439)'),
]
for cx, col, yr, l1, l2 in nodes:
    r = 7.5 if col == '#dc2626' else 6.5
    out.append(f'<circle cx="{cx}" cy="{y_line}" r="{r}" fill="{col}" stroke="#fff" stroke-width="1.6"/>')
    out.append(f'<text x="{cx}" y="{y_line+21}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="{col}">{yr}</text>')
    out.append(f'<text x="{cx}" y="{y_line+36}" text-anchor="middle" font-size="10" font-weight="bold" fill="#0f172a">{l1}</text>')
    out.append(f'<text x="{cx}" y="{y_line+50}" text-anchor="middle" font-size="9.5" fill="#475569">{l2}</text>')

out.append('<text x="500" y="226" text-anchor="middle" font-size="9.5" fill="#475569">Verified from original 3,000 px Getty IIIF scan FL4156595.jpg (http://hdl.handle.net/10020/2012m54_fl4156595); Present Loc blank in Getty CSV.</text>')

# Panel (b): Sub-centimetre Dimensional Agreement across all 40 unlinked Getty -> NGA/Met records
out.append('<text x="500" y="266" text-anchor="middle" font-size="12.5" font-weight="bold" fill="#1e293b">(b) Sub-Centimetre Dimensional Agreement Across All 40 Verified Unlinked Getty Knoedler Linkages (Median &#x0394; = 0.34 cm)</text>')
# Clean horizontal legend bar ABOVE the chart box so ZERO data bars can ever touch it
out.append('<rect x="85" y="274" width="865" height="24" rx="4" fill="#f8fafc" stroke="#cbd5e1" stroke-width="0.8"/>')
for lx_i, (col, txt) in [
    (112, ('#dc2626', 'Missing NGA provenance bridge (n = 1; Legros 1963.1.1)')),
    (452, ('#1d4ed8', 'Unlinked Getty &#x2192; NGA records (n = 19)')),
    (715, ('#d97706', 'Unlinked Getty &#x2192; Met records (n = 20)')),
]:
    out.append(f'<rect x="{lx_i}" y="280.5" width="11" height="11" fill="{col}"/>')
    out.append(f'<text x="{lx_i+17}" y="289.5" font-size="10.2" fill="#1e293b">{txt}</text>')

x0, y0, pw, ph = 85, 306, 865, 172
out.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#fbfcfe" stroke="#222" stroke-width="1.1"/>')

# 10 bins of width 0.1 cm from 0.0 to 1.0 cm, stacked by NGA bridge (red), NGA unlinked (blue), Met unlinked (amber)
bins = [{'bridge': 0, 'nga': 0, 'met': 0} for _ in range(10)]
for r in rows:
    d = float(r['dim_delta_cm'])
    bi = min(9, int(d * 10.0))
    if r['category'] == 'missing_museum_provenance_bridge':
        bins[bi]['bridge'] += 1
    elif r['museum'] == 'National Gallery of Art':
        bins[bi]['nga'] += 1
    else:
        bins[bi]['met'] += 1

ymax = 14
def sy(v): return y0 + ph - (v / ymax) * ph

for yt in [0, 2, 4, 6, 8, 10, 12, 14]:
    ty = sy(yt)
    out.append(f'<line x1="{x0}" y1="{ty:.1f}" x2="{x0+pw}" y2="{ty:.1f}" stroke="#e2e8f0" stroke-width="0.7"/>')
    out.append(f'<text x="{x0-8}" y="{ty+3.5:.1f}" text-anchor="end" font-size="10.5" fill="#333">{yt}</text>')

bw = pw / 10.0
for i, b in enumerate(bins):
    bx = x0 + i * bw + 12
    barw = bw - 24
    cum = 0
    for key, col in [('bridge', '#dc2626'), ('nga', '#1d4ed8'), ('met', '#d97706')]:
        cnt = b[key]
        if cnt:
            y_top = sy(cum + cnt)
            y_bot = sy(cum)
            out.append(f'<rect x="{bx:.1f}" y="{y_top:.1f}" width="{barw:.1f}" height="{y_bot - y_top:.1f}" fill="{col}" stroke="#fff" stroke-width="0.8"/>')
            cum += cnt
    if cum:
        out.append(f'<text x="{bx + barw/2:.1f}" y="{sy(cum) - 5:.1f}" text-anchor="middle" font-size="10.5" font-weight="bold" fill="#1e293b">{cum}</text>')
    lbl = f"{i*0.1:.1f}&#x2013;{(i+1)*0.1:.1f}"
    out.append(f'<text x="{bx + barw/2:.1f}" y="{y0+ph+16}" text-anchor="middle" font-size="10" fill="#333">{lbl}</text>')

out.append(f'<text x="{x0+pw/2:.1f}" y="{y0+ph+38}" text-anchor="middle" font-size="11" fill="#111">Max-axis Dimension Residual &#x0394;dim = max(|&#x0394;H|, |&#x0394;W|) between Knoedler inches (&#x00D7;2.54) and Museum cm</text>')
out.append(f'<text x="{x0-42}" y="{y0+ph/2:.1f}" text-anchor="middle" font-size="11" fill="#111" transform="rotate(-90 {x0-42} {y0+ph/2:.1f})">Paintings (count)</text>')

out.append('</svg>\n')
svg_path = PKG / 'FIG1_knoedler_provenance.svg'
svg_path.write_text('\n'.join(out))
print(f"Wrote {svg_path.name} ({svg_path.stat().st_size:,} bytes, rows={len(rows)})")
