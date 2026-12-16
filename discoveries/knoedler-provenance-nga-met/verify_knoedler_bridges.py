#!/usr/bin/env python3
"""Standalone read-only deterministic verifier for:
Cross-Archive Provenance Linking of the Getty Knoedler Stock Books (1848-1971)
to the National Gallery of Art and Metropolitan Museum of Art.

Usage:
  python3 verify_knoedler_bridges.py
"""
from __future__ import annotations
import csv, json, re, sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
FRAC_RE = re.compile(r'(\d+)\s+(\d+)/(\d+)|(\d+)/(\d+)|(\d+(?:\.\d+)?)')

def parse_in_pair(s: str) -> tuple[float, float] | None:
    parts = re.split(r'\s*[xX×]\s*', str(s or '').strip())
    if len(parts) < 2:
        return None
    vals = []
    for p in parts[:2]:
        m = FRAC_RE.search(p)
        if not m:
            return None
        if m.group(1) is not None:
            v = float(m.group(1)) + float(m.group(2)) / float(m.group(3))
        elif m.group(4) is not None:
            v = float(m.group(4)) / float(m.group(5))
        else:
            v = float(m.group(6))
        vals.append(v * 2.54)
    return vals[0], vals[1]

def parse_cm_pair(s: str) -> tuple[float, float] | None:
    parts = re.split(r'\s*[xX×]\s*', str(s or '').strip())
    if len(parts) < 2:
        return None
    return float(parts[0]), float(parts[1])

def main() -> int:
    rows = list(csv.DictReader((PKG / 'verified_linkages.csv').open(encoding='utf-8')))
    neg = json.loads((PKG / 'negative_controls.json').read_text(encoding='utf-8'))

    assert len(rows) == 40, f"Expected 40 verified rows, got {len(rows)}"
    seen_pairs = set()
    deltas = []
    by_cat = {}
    legros = None

    for r in rows:
        key = (r['getty_pi_id'], r['museum'], r['museum_acc'])
        assert key not in seen_pairs, f"Duplicate pair: {key}"
        seen_pairs.add(key)

        k_cm = parse_in_pair(r['knoedler_dims_in'])
        m_cm = parse_cm_pair(r['museum_dims_cm'])
        assert k_cm is not None and m_cm is not None, f"Unparseable dims on {key}"
        d_recomp = round(min(
            max(abs(k_cm[0] - m_cm[0]), abs(k_cm[1] - m_cm[1])),
            max(abs(k_cm[0] - m_cm[1]), abs(k_cm[1] - m_cm[0])),
        ), 2)
        d_rec = float(r['dim_delta_cm'])
        assert abs(d_recomp - d_rec) <= 0.05, f"Dim delta mismatch on {key}: {d_recomp} vs {d_rec}"
        assert d_recomp <= 1.05, f"Dim delta > 1.05 cm on {key}: {d_recomp}"
        deltas.append(d_recomp)
        ck = (r['category'], r['museum'])
        by_cat[ck] = by_cat.get(ck, 0) + 1
        assert r['rosetta_handle'].startswith('http://hdl.handle.net/10020/'), f"Bad Rosetta handle on {key}"
        if r['getty_pi_id'] == 'K-29203':
            legros = r

    assert legros is not None, "Missing primary Legros bridge K-29203"
    assert legros['museum_acc'] == '1963.1.1'
    assert legros['category'] == 'missing_museum_provenance_bridge'
    assert legros['primary_ink_verified'] == 'True'
    assert legros['knoedler_cited_in_museum_csv'] == 'False'
    assert legros['knoedler_stock_no'] == 'A2434'
    assert abs(float(legros['dim_delta_cm']) - 0.24) <= 0.02

    assert by_cat[('missing_museum_provenance_bridge', 'National Gallery of Art')] == 1
    assert by_cat[('unlinked_getty_record', 'National Gallery of Art')] == 19
    assert by_cat[('unlinked_getty_record', 'Metropolitan Museum of Art')] == 20
    assert len(neg['negative_controls']) == 4

    deltas_sorted = sorted(deltas)
    med = round(0.5 * (deltas_sorted[19] + deltas_sorted[20]), 2)
    out = {
        'total_verified_linkages': len(rows),
        'missing_museum_provenance_bridges': 1,
        'unlinked_getty_to_nga': 19,
        'unlinked_getty_to_met': 20,
        'negative_controls_documented': len(neg['negative_controls']),
        'median_dim_delta_cm': med,
        'max_dim_delta_cm': max(deltas_sorted),
        'legros_bridge': {
            'nga_acc': legros['museum_acc'],
            'getty_pi_id': legros['getty_pi_id'],
            'stock_no': legros['knoedler_stock_no'],
            'dim_delta_cm': float(legros['dim_delta_cm']),
            'rosetta_handle': legros['rosetta_handle'],
        },
        'all_pass': True,
    }
    print(json.dumps(out, indent=2))
    print("VERIFY_KNOEDLER_BRIDGES: PASS")
    return 0

if __name__ == '__main__':
    sys.exit(main())
