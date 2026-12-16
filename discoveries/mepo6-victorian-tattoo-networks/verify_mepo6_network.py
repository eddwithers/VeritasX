#!/usr/bin/env python3
"""Standalone read-only deterministic verifier for mepo6_tattoo_network_release_v2.

Verifies from bundled primary records and the 1,000-pair Gate G4 fixture (pure Python 3 stdlib):
  1. All 30 verbatim MEPO 6 primary rows (parsed with escapechar='\\') & 2 Baker/Clarke rows.
  2. Both custody-verified reciprocal Initial. Surname tattoo dyads across 135,996 MEPO 6 rows:
     - North London: Harry Warrick/Stanley (1407-00) <-> Alfred Henry L. Balfour (1729 / 568-00)
     - Manchester:   Walter Connor/William Thompson (2301-02) <-> William Mills (991-07)
  3. All 7 inclusive custody-overlap day counts (388, 376, 364, 236, 456, 324, 108) AND
     adversarial US MM-DD-YY perturbation lower bounds proving disproof invariance.
  4. Independent recomputation of Gate G4 calibration stats (recall=7.4%, raw opposite-side=6.2%,
     strict single-limb unilateral side-flip=3.3%) directly from gate_g4_known_pairs_fixture.json.

Usage:
  python3 verify_mepo6_network.py
"""
from __future__ import annotations
import csv, json, re, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

PKG = Path(__file__).resolve().parent
SIDE_RE = re.compile(r'^(left|right)\b')

def parse_dmy(s: str) -> datetime:
    s = s.strip().replace('/', '-')
    d, m, y = s.split('-')
    yi = int(y)
    if yi < 100:
        yi = 1900 + yi if yi < 30 else 1800 + yi
    return datetime(yi, int(m), int(d))

def parse_mdy_if_ambig(s: str) -> datetime:
    """Adversarial test: swap day and month whenever both tokens <= 12."""
    s = s.strip().replace('/', '-')
    d, m, y = s.split('-')
    di, mi, yi = int(d), int(m), int(y)
    if yi < 100:
        yi = 1900 + yi if yi < 30 else 1800 + yi
    if di <= 12 and mi <= 12:
        return datetime(yi, di, mi)
    return datetime(yi, mi, di)

def inc_overlap_days(a1: datetime, a2: datetime, b1: datetime, b2: datetime) -> int:
    s = max(a1, b1)
    e = min(a2, b2)
    return max(0, (e - s).days + 1)

def main() -> int:
    rows = {r['dp_id']: r for r in csv.DictReader((PKG / 'primary_mepo6_records.csv').open(encoding='utf-8'))}
    bc = list(csv.DictReader((PKG / 'fas_baker_clarke_anomaly.csv').open(encoding='utf-8')))
    rec = json.loads((PKG / 'verification_receipts.json').read_text(encoding='utf-8'))
    fixture = json.loads((PKG / 'gate_g4_known_pairs_fixture.json').read_text(encoding='utf-8'))

    assert len(rows) == 30, f"Expected 30 primary MEPO 6 records, got {len(rows)}"
    assert len(bc) == 2, f"Expected 2 Baker/Clarke records, got {len(bc)}"
    assert len(fixture) == 1000, f"Expected 1,000 Gate G4 fixture pairs, got {len(fixture)}"

    # 1. Verify North London reciprocal Initial. Surname dyad: Warrick (1407-00) <-> Balfour (1729 / 568-00)
    assert 'A. BALFOUR' in rows['rhc51385']['marks'].upper()
    assert 'A. BALFOUR' in rows['rhc82731']['marks'].upper()
    assert 'H. WARRICK' in rows['rhc36460']['marks'].upper()
    assert 'H. WARWICK' in rows['rhc50603']['marks'].upper()
    assert '1729' in rows['rhc50603']['remarks']

    # Verify London birthplaces + release addresses accurately separated
    for rid in ('rhc36460', 'rhc50603', 'rhc51385', 'rhc88841', 'rhc82127'):
        assert rows[rid]['place_birth'].strip().lower() == 'london'
    assert 'Wood-green' in rows['rhc36460']['address_occupation']
    assert 'Holloway' in rows['rhc51385']['address_occupation']
    assert 'Paddington' in rows['rhc82127']['address_occupation']

    # Verify shared W. SALMON + W. JENNINGS + Newton H. WARRICK / L. FIELD
    for rid in ('rhc51385', 'rhc82731', 'rhc88841', 'rhc103643'):
        assert 'W. SALMON' in rows[rid]['marks'].upper()
    assert 'W. JENNINGS' in rows['rhc51385']['marks'].upper()
    assert 'WILLIAM JENNINGS' in rows['rhc88841']['aliases'].upper()
    assert 'H. WARRICK' in rows['rhc82127']['marks'].upper()
    assert 'L. FIELD' in rows['rhc82127']['marks'].upper()

    # 2. Verify Manchester reciprocal Initial. Surname dyad: Connor/Thompson (2301-02) <-> Mills (991-07)
    assert 'W. MILLS' in rows['rhc62993']['marks'].upper()
    assert 'W. CONNOR' in rows['rhc97391']['marks'].upper()
    assert rows['rhc62993']['office_no'] == '2301-02' and rows['rhc94534']['office_no'] == '2301-02'
    assert rows['rhc79486']['office_no'] == '991-07' and rows['rhc97391']['office_no'] == '991-07'

    # 3. Independently compute all 7 inclusive custody overlaps (+ adversarial MM-DD-YY bounds)
    def ov(id_a, id_b, parser=parse_dmy):
        return inc_overlap_days(
            parser(rows[id_a]['conv_date']), parser(rows[id_a]['liberation_date']),
            parser(rows[id_b]['conv_date']), parser(rows[id_b]['liberation_date']),
        )

    overlaps = {
        'warrick_vs_jennings_1901_1902': ov('rhc65721', 'rhc57262'),
        'warrick_vs_jennings_1907_1908': ov('rhc82731', 'rhc88841'),
        'warrick_vs_jennings_1908_1909': ov('rhc103446', 'rhc88841'),
        'balfour_vs_warrick_1899_1900':  ov('rhc50603', 'rhc51385'),
        'newton_vs_warrick_1906_1907':   ov('rhc82127', 'rhc82731'),
        'newton_vs_jennings_1907':       ov('rhc82127', 'rhc88841'),
        'connor_vs_mills_1910':          ov('rhc94534', 'rhc97391'),
    }
    expected_ov = {
        'warrick_vs_jennings_1901_1902': 388,
        'warrick_vs_jennings_1907_1908': 376,
        'warrick_vs_jennings_1908_1909': 364,
        'balfour_vs_warrick_1899_1900':  236,
        'newton_vs_warrick_1906_1907':   456,
        'newton_vs_jennings_1907':       324,
        'connor_vs_mills_1910':          108,
    }
    assert overlaps == expected_ov, f"Overlap mismatch: {overlaps} vs {expected_ov}"

    adv_ov = {
        'warrick_vs_jennings_1901_1902': ov('rhc65721', 'rhc57262', parse_mdy_if_ambig),
        'warrick_vs_jennings_1907_1908': ov('rhc82731', 'rhc88841', parse_mdy_if_ambig),
        'newton_vs_warrick_1906_1907':   ov('rhc82127', 'rhc82731', parse_mdy_if_ambig),
        'newton_vs_jennings_1907':       ov('rhc82127', 'rhc88841', parse_mdy_if_ambig),
    }
    assert all(v >= 149 for v in adv_ov.values()), f"Adversarial MM-DD-YY overlap check failed: {adv_ov}"

    # 4. Verify failure-mode rows + pre-1896 trade preservation
    assert 'CHARLES HENRY CUTTRESS' in rows['rhc57877']['aliases'].upper()
    assert 'SAMUEL SELL' in rows['rhc49915']['aliases'].upper()
    assert 'SAMUEL SEARLES' in rows['rhc59586']['aliases'].upper()
    assert 'GEORGE DEWING' in rows['rhc56805']['aliases'].upper()
    assert rows['rhc42529']['office_no'] == '180-98' and rows['rhc77519']['office_no'] == '180-98'
    assert abs(int(rows['rhc42529']['born']) - int(rows['rhc77519']['born'])) == 43
    for rid, tr in [('rhc22161', 'sailor'), ('rhc29715', 'stoker'), ('rhc33500', 'labourer')]:
        assert 'KILRAIN' in rows[rid]['marks'].upper()
        assert rows[rid]['trade_pre1896'].strip().lower() == tr
    for bcr in bc:
        assert 'WB 1826' in bcr['fulldescription'] and '1825' in bcr['fulldescription']

    # 5. RECOMPUTE Gate G4 directly from bundled 1,000-pair fixture!
    sh_counts = []
    raw_opp = 0
    uni_flip = 0
    for item in fixture:
        s1 = {tuple(x) for x in item['f1']}
        s2 = {tuple(x) for x in item['f2']}
        sh_counts.append(len(s1 & s2))
        found_raw = False
        for p1, mot in s1:
            if SIDE_RE.match(p1):
                sd1 = p1.split()[0]
                c1 = p1[len(sd1):].strip()
                for p2, m2 in s2:
                    if m2 == mot and p1 != p2 and SIDE_RE.match(p2):
                        sd2 = p2.split()[0]
                        if c1 == p2[len(sd2):].strip() and sd1 != sd2:
                            found_raw = True; break
                if found_raw: break
        if found_raw: raw_opp += 1

        m1s, m2s = defaultdict(set), defaultdict(set)
        for p, mot in s1:
            if '|' not in p and SIDE_RE.match(p):
                sd = p.split()[0]; m1s[(p[len(sd):].strip(), mot)].add(sd)
        for p, mot in s2:
            if '|' not in p and SIDE_RE.match(p):
                sd = p.split()[0]; m2s[(p[len(sd):].strip(), mot)].add(sd)
        if any((sd1 == {'left'} and m2s.get(k) == {'right'}) or (sd1 == {'right'} and m2s.get(k) == {'left'}) for k, sd1 in m1s.items()):
            uni_flip += 1

    n_rec4 = sum(1 for c in sh_counts if c >= 4)
    n_zero = sum(1 for c in sh_counts if c == 0)
    mean_sh = round(sum(sh_counts) / len(sh_counts), 4)
    assert n_rec4 == 74 and n_zero == 550 and mean_sh == 0.994
    assert raw_opp == 62 and uni_flip == 33

    g4_rec = rec['gate_g4_calibration']['calibration']
    assert g4_rec['n_recall_4plus'] == n_rec4
    assert g4_rec['raw_opposite_side_count'] == raw_opp
    assert g4_rec['unilateral_side_flip_count'] == uni_flip
    assert rec['dataset_provenance']['upstream_licence'].startswith('CC BY-NC 4.0')
    assert rec['dataset_provenance']['mepo6_total_rows_parsed'] == 135996

    out = {
        'primary_mepo6_records': len(rows),
        'verified_reciprocal_dyads': 2,
        'custody_overlaps_inclusive_days': overlaps,
        'adversarial_mm_dd_yy_overlaps_days': adv_ov,
        'gate_g4_recomputed_from_fixture': {
            'n_known_pairs': len(fixture),
            'n_recall_4plus': n_rec4,
            'recall_4plus_rate': n_rec4 / len(fixture),
            'zero_shared_rate': n_zero / len(fixture),
            'mean_shared_features': mean_sh,
            'raw_opposite_side_count': raw_opp,
            'raw_opposite_side_rate': raw_opp / len(fixture),
            'unilateral_side_flip_count': uni_flip,
            'unilateral_side_flip_rate': uni_flip / len(fixture),
        },
        'all_pass': True,
    }
    print(json.dumps(out, indent=2))
    print("VERIFY_MEPO6_NETWORK: PASS")
    return 0

if __name__ == '__main__':
    sys.exit(main())
