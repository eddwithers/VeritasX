#!/usr/bin/env python3
"""Generate byte-deterministic 2-panel vector SVG figure (FIG1_mepo6_tattoo_network.svg)
for mepo6_tattoo_network_release_v2:
  - Accurate London birthplaces + release addresses (addressOccupation)
  - Consistent birth-year & height ranges matching primary_mepo6_records.csv
  - Newton's 'H. WARRICK' & 'L. FIELD' marks cleanly shown
  - Custody Gantt showing all 3 Warrick-Jennings overlaps (388 d, 376 d, 364 d),
    Balfour-Warrick overlap (236 d), Newton overlaps (456 d / 324 d),
    revoked-licence release markers (not invented continuous bars) for rhc101944/rhc103643,
    and footer summary of the second custody-verified Manchester dyad (Connor <-> Mills, 108 d).
"""
from __future__ import annotations
from datetime import datetime
from pathlib import Path

PKG = Path(__file__).resolve().parent

W, H = 1080, 645
out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" style="background:#ffffff;font-family:Helvetica,Arial,sans-serif">',
    '<defs>',
    '<marker id="arr-red" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#dc2626"/></marker>',
    '<marker id="arr-blue" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/></marker>',
    '<marker id="arr-slate" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>',
    '</defs>',
    '<text x="540" y="27" text-anchor="middle" font-size="16" font-weight="bold" fill="#111">MEPO 6 (1881&#x2013;1925, 135,996 Rows): North London Reciprocal Tattoo Network &amp; Custody-Overlap Disproof</text>',
]

# Panel (a): Directed Mutual-Name Tattoo Social Graph
out.append('<text x="540" y="52" text-anchor="middle" font-size="12.2" font-weight="bold" fill="#1e293b">(a) Directed Initial.-Surname Tattoo Network (Sole Rare-Surname Reciprocal Dyad, &#x2264;5 MEPO 6 Individuals)</text>')
out.append('<rect x="32" y="62" width="1016" height="252" rx="6" fill="#f8fafc" stroke="#334155" stroke-width="1.1"/>')

def box(x, y, w, h, fill, stroke, l1, l2, l3):
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>')
    out.append(f'<text x="{x+w/2:.1f}" y="{y+19}" text-anchor="middle" font-size="11.2" font-weight="bold" fill="#0f172a">{l1}</text>')
    out.append(f'<text x="{x+w/2:.1f}" y="{y+35}" text-anchor="middle" font-size="9.5" fill="#334155">{l2}</text>')
    out.append(f'<text x="{x+w/2:.1f}" y="{y+50}" text-anchor="middle" font-size="9.2" fill="#475569">{l3}</text>')

def pill(cx, cy, w, txt, col, bg='#ffffff'):
    out.append(f'<rect x="{cx-w/2:.1f}" y="{cy-9.5:.1f}" width="{w}" height="17" rx="4" fill="{bg}" stroke="{col}" stroke-width="0.7" opacity="0.96"/>')
    out.append(f'<text x="{cx:.1f}" y="{cy+2.5:.1f}" text-anchor="middle" font-size="9.4" font-weight="bold" fill="{col}">{txt}</text>')

box(48,  80, 236, 62, '#eff6ff', '#1d4ed8', 'Alfred Henry L. Balfour', '1729 [1729-96] &amp; 568-00 (2 exams)', 'b. 1878 London (Wood Green addr.; 64&#x2013;65 in.)')
box(420, 80, 240, 62, '#fef2f2', '#dc2626', 'Harry Warrick / Stanley', '1407-00 (5 exams, 1900&#x2013;1918)', 'b. 1878&#x2013;79 London (Holloway addr.; 65.0&#x2013;65.5 in.)')
box(796, 80, 236, 62, '#fff7ed', '#c2410c', 'William Jennings / John Field', '319-02 (4 exams, 1902&#x2013;1912)', 'b. 1876&#x2013;80 London (Tailor; 64.5&#x2013;65.0 in.)')
box(118, 224, 304, 64, '#f0fdf4', '#15803d', 'Henry Oliver Newton', '2239-07 (rhc82127, 1907) &#x2022; b. 1879 London', 'Paddington addr. (62.5 in.); also bears "L. FIELD" r. arm')
box(665, 224, 275, 64, '#f1f5f9', '#64748b', 'Shared Tattoo Hub: "W. SALMON"', 'Occurs exactly 4 times in 135,996 MEPO 6 rows', 'Tattooed on right arm/wrist of BOTH Warrick &amp; Field')

# Edge 1: RECIPROCAL Balfour <-> Warrick
out.append('<line x1="284" y1="97" x2="418" y2="97" stroke="#dc2626" stroke-width="2.2" marker-end="url(#arr-red)"/>')
pill(351, 85, 118, '"H. WARRICK" (leg)', '#b91c1c', '#fef2f2')
out.append('<line x1="420" y1="127" x2="286" y2="127" stroke="#dc2626" stroke-width="2.2" marker-end="url(#arr-red)"/>')
pill(351, 140, 126, '"A. BALFOUR" (l. arm)', '#b91c1c', '#fef2f2')

# Edge 2: Warrick -> Jennings
out.append('<line x1="660" y1="111" x2="794" y2="111" stroke="#1d4ed8" stroke-width="2.1" marker-end="url(#arr-blue)"/>')
pill(727, 96, 124, '"W. JENNINGS" (l. arm)', '#1d4ed8', '#eff6ff')

# Edge 3: Newton -> Warrick (unbroken diagonal arrow, pill offset left!)
out.append('<line x1="340" y1="224" x2="472" y2="144" stroke="#1d4ed8" stroke-width="1.9" marker-end="url(#arr-blue)"/>')
pill(310, 176, 120, '"H. WARRICK" (l. arm)', '#1d4ed8', '#eff6ff')

# Edge 4: Warrick & Jennings -> W. SALMON hub (unbroken dashed arrows, pills offset outside!)
out.append('<line x1="590" y1="142" x2="725" y2="222" stroke="#475569" stroke-width="1.8" stroke-dasharray="4,3" marker-end="url(#arr-slate)"/>')
out.append('<line x1="875" y1="142" x2="835" y2="222" stroke="#475569" stroke-width="1.8" stroke-dasharray="4,3" marker-end="url(#arr-slate)"/>')
pill(576, 194, 128, '"W. SALMON" (r. arm)', '#334155', '#f8fafc')
pill(942, 186, 134, '"W. SALMON" (r. wrist)', '#334155', '#f8fafc')

# Small note inside Panel (a) bottom
out.append('<text x="540" y="305" text-anchor="middle" font-size="9.4" fill="#475569">Lifting the common-surname filter across all 135,996 rows yields a 2nd custody-verified reciprocal dyad in Manchester: W. Connor/Thompson (2301-02) &#x2194; W. Mills (991-07; 108 d overlap).</text>')

# Panel (b): Custody-Overlap Gantt Chart (1895 - 1918)
out.append('<text x="540" y="342" text-anchor="middle" font-size="12.2" font-weight="bold" fill="#1e293b">(b) Custody-Overlap Proof (Inclusive Days): Simultaneous Incarceration Across Distinct Prisons Disproves Alias Hypothesis</text>')
x0, y0, pw, ph = 215, 354, 830, 196
out.append(f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" fill="#fbfcfe" stroke="#222" stroke-width="1.1"/>')

t_min = datetime(1895, 1, 1).toordinal()
t_max = datetime(1919, 1, 1).toordinal()
def sx(y, m=1, d=1):
    t = datetime(y, m, d).toordinal()
    return x0 + (t - t_min) / (t_max - t_min) * pw

for yr in range(1895, 1920, 2):
    gx = sx(yr)
    out.append(f'<line x1="{gx:.1f}" y1="{y0}" x2="{gx:.1f}" y2="{y0+ph}" stroke="#e2e8f0" stroke-width="0.7"/>')
    out.append(f'<text x="{gx:.1f}" y="{y0+ph+16}" text-anchor="middle" font-size="10.2" fill="#333">{yr}</text>')

# Highlight all simultaneous-custody overlap windows (Balfour-Warrick 236d in blue tint, Warrick-Jennings 388d / 376d / 364d in red tint!)
ox1, ox2 = sx(1899, 7, 4), sx(1900, 2, 24)
out.append(f'<rect x="{ox1:.1f}" y="{y0}" width="{ox2-ox1:.1f}" height="{ph}" fill="#bfdbfe" opacity="0.45"/>')
out.append(f'<text x="{(ox1+ox2)/2:.1f}" y="{y0+14}" text-anchor="middle" font-size="9" font-weight="bold" fill="#1e3a8a">236 d</text>')

for (y1, m1, d1, y2, m2, d2, lbl) in [
    (1901, 1, 15, 1902, 2, 6, '388 d'),
    (1907, 2, 8,  1908, 2, 18, '376 d'),
    (1908, 5, 12, 1909, 5, 10, '364 d'),
]:
    ox1, ox2 = sx(y1, m1, d1), sx(y2, m2, d2)
    out.append(f'<rect x="{ox1:.1f}" y="{y0}" width="{ox2-ox1:.1f}" height="{ph}" fill="#fecaca" opacity="0.45"/>')
    out.append(f'<text x="{(ox1+ox2)/2:.1f}" y="{y0+14}" text-anchor="middle" font-size="9.4" font-weight="bold" fill="#991b1b">{lbl}</text>')

tracks = [
    ('A. Balfour (568-00)', '#1d4ed8', [
        (1895,5,25, 1896,5,23, 'W. Scrubs'),
        (1899,4,10, 1900,2,24, 'Pentonville'),
    ]),
    ('H. Warrick (1407-00)', '#dc2626', [
        (1899,7,4,  1900,5,22, 'W. Scrubs'),
        (1900,7,7,  1904,5,16, 'Parkhurst (5y ps)'),
        (1905,1,3,  1908,2,18, 'Parkhurst (3y ps)'),
        (1908,5,12, 1912,1,29, 'Wakefield'),
        (1912,5,11, 1918,3,5,  'Camp Hill'),
    ]),
    ('W. Jennings / Field (319-02)', '#c2410c', [
        (1901,1,15, 1902,2,6,  'W. Scrubs'),
        (1907,2,8,  1909,5,10, 'Dartmoor'),
    ]),
    ('H. O. Newton (2239-07)', '#15803d', [
        (1906,9,29, 1907,12,28, 'W. Scrubs'),
    ]),
]

for ti, (label, col, bars) in enumerate(tracks):
    cy = y0 + 44 + ti * 40
    out.append(f'<text x="{x0-10}" y="{cy+4}" text-anchor="end" font-size="11" font-weight="bold" fill="{col}">{label}</text>')
    out.append(f'<line x1="{x0}" y1="{cy}" x2="{x0+pw}" y2="{cy}" stroke="#f1f5f9" stroke-width="1"/>')
    for (y1, m1, d1, y2, m2, d2, plbl) in bars:
        bx1, bx2 = sx(y1, m1, d1), sx(y2, m2, d2)
        bw = max(8.0, bx2 - bx1)
        out.append(f'<rect x="{bx1:.1f}" y="{cy-10}" width="{bw:.1f}" height="20" rx="3" fill="{col}" opacity="0.88" stroke="#111" stroke-width="0.5"/>')
        if bw >= 58:
            out.append(f'<text x="{bx1+bw/2:.1f}" y="{cy+3.5}" text-anchor="middle" font-size="9.2" font-weight="bold" fill="#fff">{plbl}</text>')
        else:
            out.append(f'<text x="{bx1+bw/2:.1f}" y="{cy-13}" text-anchor="middle" font-size="8.6" font-weight="bold" fill="{col}">{plbl}</text>')

# Mark Jennings/Field revoked-licence releases (rhc101944: 10 Oct 1911; rhc103643: 20 Jan 1912) cleanly as diamond markers (recommittal dates unrecorded!)
cy_j = y0 + 44 + 2 * 40
for (ry, rm, rd, lbl) in [(1911, 10, 10, '2nd lic.'), (1912, 1, 20, '3rd lic.')]:
    dx = sx(ry, rm, rd)
    out.append(f'<polygon points="{dx:.1f},{cy_j-6} {dx+5:.1f},{cy_j} {dx:.1f},{cy_j+6} {dx-5:.1f},{cy_j}" fill="#c2410c" stroke="#111" stroke-width="0.7"/>')
out.append(f'<text x="{sx(1911,12,1)+6:.1f}" y="{cy_j-12}" text-anchor="middle" font-size="8.6" font-weight="bold" fill="#c2410c">2nd/3rd lic. releases</text>')

out.append('<text x="540" y="592" text-anchor="middle" font-size="10" fill="#475569">Shaded bands mark inclusive simultaneous custody: blue = Balfour&#x2013;Warrick (236 d); red = Warrick&#x2013;Jennings/Field (388 d, 376 d, 364 d; Newton also overlaps 456 d &amp; 324 d).</text>')
out.append('<text x="540" y="608" text-anchor="middle" font-size="9.5" fill="#64748b">Diamonds mark revoked-licence release dates (rhc101944, rhc103643; recommittal dates unrecorded). All North London disproofs verified invariant under adversarial MM-DD-YY perturbation.</text>')
out.append('</svg>\n')
svg_path = PKG / 'FIG1_mepo6_tattoo_network.svg'
svg_path.write_text('\n'.join(out))
print(f"Wrote {svg_path.name} ({svg_path.stat().st_size:,} bytes)")
