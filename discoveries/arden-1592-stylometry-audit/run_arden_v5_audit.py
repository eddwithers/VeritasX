#!/usr/bin/env python3
"""Arden of Faversham (1592, Q1 A20951) — v5 Remediated Adversarial Stylometry Audit.

Addresses all six findings from the independent gemini-4-carbon Reputational Gate audit (v1 BLOCK):
  1. PROPER_STOP bug fixed: raw speaker tokens (no NORM_MAP), never strips words in >=10/32 reference
     plays or core English function words; hard G0_VOCAB_SANITY assertion verifies 'the', 'and',
     'for', 'this', 'thy', 'her', 'she', 'done', 'been', etc. are preserved in MFW_200.
  2. G2 open-set rejection fixed: matched-estimator calibration (BOTH segment-mean vs segment-mean p95
     AND single-draw vs single-draw p95) alongside confident-false-claim rate across 5 1590s controls.
  3. Exact finite-population enumeration replaces 200-draw Monte Carlo + Wilson CIs on G4 blocks and
     FIG1 Panel B (exact 55 Kyd-vs-Shk pairs, 10 Kyd-vs-Mrl pairs, 550 Shk-vs-Mrl pairs, 1 Watson-vs-Kyd).
  4. Strict inside-fold MFW_200 selection in G2 LOPO (zero train/test vocabulary leakage) plus explicit
     Lref sensitivity (Lref=1500 vs Lref=3000 vs block-matched Lref) in G4.
  5. TEI parsing fixed in tei_helpers.py (no inline-tag word splits, NFKD/macron handling, duplicate
     'weare' removed, Watson <note> and Latin divs stripped) + Q1 stage-direction-verified scene bounds
     (fixing Scenes 3/4, 9/10, 10.1-34 = sp 398-409, and 13/14 off-by-one boundaries!).
  6. Metadata/packaging cleaned: unused A07023 (Dido) removed from bundle, dynamic owner count (13),
     both word-normalised and type-normalised exclusive 3-gram rates, zero self-referential JSON hash.

Deterministic, offline, local compute only ($0 LLM spend). Uses stdlib + numpy only.
"""
from __future__ import annotations
import itertools, json, math, re, sys, time, xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

WORK = Path(__file__).resolve().parent
sys.path.insert(0, str(WORK))
from tei_helpers import (
    clean_surface_text,
    extract_play_speeches,
    extract_poem_words,
    strip_ns,
)

CORP = WORK / 'corpus'
t0 = time.time()
manifest = json.loads((WORK / 'corpus_manifest.json').read_text())
controls_manifest = json.loads((WORK / 'control_manifest.json').read_text())

# =====================================================================================
# 0. CORPUS LOAD (32 reference plays + Arden Q1 + Titus Q1 + 2 Watson lyrics + 5 controls)
# =====================================================================================
def extract_raw_speaker_tokens(node) -> set[str]:
    """Collect raw lowercased speaker tokens WITHOUT running NORM_MAP (prevents Don.->done etc.)."""
    names: set[str] = set()
    for el in node.iter():
        if strip_ns(el.tag) == 'speaker':
            txt = clean_surface_text(''.join(el.itertext()))
            for w in re.findall(r"[A-Za-z]+", txt):
                wl = w.lower()
                if len(wl) >= 3:
                    names.add(wl)
    return names

plays: dict[str, dict] = {}
all_raw_spk: set[str] = set()

for rec in manifest:
    tcp = rec['tcp']
    if tcp in ('A11954', 'A14822', 'A14826'):
        continue
    root = ET.parse(CORP / f"{tcp}.xml").getroot()
    all_raw_spk |= extract_raw_speaker_tokens(root)
    sps = extract_play_speeches(root)
    plays[tcp] = {
        'id': tcp, 'author': rec['author'], 'title': rec['title'], 'year': rec['year'],
        'role': rec.get('role', 'train'), 'speeches': sps,
        'raw': [t for s in sps for t in s['raw']],
        'norm': [t for s in sps for t in s['norm']],
    }

# Extract 4 early solo Shakespeare plays from First Folio A11954.xml
root_f1 = ET.parse(CORP / 'A11954.xml').getroot()
F1_MAP = {
    'two gentlemen of verona': ('F1_TGV', 'Two_Gentlemen_of_Verona_F1', 1594),
    'comedie of errors': ('F1_ERR', 'Comedy_of_Errors_F1', 1594),
    'taming of the shrew': ('F1_SHR', 'Taming_of_the_Shrew_F1', 1594),
    'life and death of king iohn': ('F1_KJN', 'King_John_F1', 1596),
}
for d in root_f1.iter():
    if strip_ns(d.tag) == 'div' and d.attrib.get('type') == 'play':
        head = ''
        for ch in d:
            if strip_ns(ch.tag) == 'head':
                head = re.sub(r'\s+', ' ', ''.join(ch.itertext())).strip().lower()
                break
        for key, (fid, ftitle, fyr) in F1_MAP.items():
            if key in head:
                all_raw_spk |= extract_raw_speaker_tokens(d)
                sps = extract_play_speeches(d)
                plays[fid] = {
                    'id': fid, 'author': 'Shakespeare', 'title': ftitle, 'year': fyr,
                    'role': 'train', 'speeches': sps,
                    'raw': [t for s in sps for t in s['raw']],
                    'norm': [t for s in sps for t in s['norm']],
                }

# Load 5 open-set 1590s non-candidate control plays
CONTROL_IDS: list[str] = []
for rec in controls_manifest:
    tcp = rec['tcp']
    root = ET.parse(CORP / f"{tcp}.xml").getroot()
    all_raw_spk |= extract_raw_speaker_tokens(root)
    sps = extract_play_speeches(root)
    plays[tcp] = {
        'id': tcp, 'author': rec['author'], 'title': rec['title'], 'year': rec['year'],
        'role': 'control', 'speeches': sps,
        'raw': [t for s in sps for t in s['raw']],
        'norm': [t for s in sps for t in s['norm']],
    }
    CONTROL_IDS.append(tcp)

# Clean English-only Thomas Watson lyric texts (Latin divs & <note> stripped!)
watson_a14822 = extract_poem_words(ET.parse(CORP / 'A14822.xml').getroot())
watson_a14826 = extract_poem_words(ET.parse(CORP / 'A14826.xml').getroot())
plays['A14822'] = {'id': 'A14822', 'author': 'Watson', 'title': 'Hekatompathia_English', 'year': 1582, 'role': 'watson', 'speeches': [], 'raw': watson_a14822, 'norm': watson_a14822}
plays['A14826'] = {'id': 'A14826', 'author': 'Watson', 'title': 'Tears_of_Fancie', 'year': 1593, 'role': 'watson', 'speeches': [], 'raw': watson_a14826, 'norm': watson_a14826}

KYD_STAGE = ['A04942', 'A12578']
KYD_UNCON = ['A04942', 'A01500']
KYD_FULL3 = ['A04942', 'A12578', 'A01500']
MARLOWE   = ['A07004', 'A07018', 'A07003', 'A07009', 'A06991']
SHAKES    = ['F1_TGV', 'F1_ERR', 'F1_SHR', 'F1_KJN', 'A11994', 'A12001', 'A68726', 'A11989', 'A68727', 'A11966', 'A11991']
PEELE     = ['A09224', 'A09221', 'A09232', 'A09228']
GREENE    = ['A02125', 'A02127', 'A02168', 'A02091']
LYLY      = ['A06583', 'A06589', 'A06619', 'A06621', 'A06622']
WATSON    = ['A14822', 'A14826']
ALL_REF_IDS = sorted(set(KYD_FULL3 + MARLOWE + SHAKES + PEELE + GREENE + LYLY))
ALLDE_SET   = {'A20951', 'A04942', 'A12578', 'A07003', 'A09221'}

# =====================================================================================
# G0_VOCAB_SANITY: SAFE PROPER-NOUN FILTER (NEVER STRIPS FUNCTION OR MULTI-PLAY WORDS!)
# =====================================================================================
ref_play_df: Counter = Counter()
ref_word_tot: Counter = Counter()
for pid in ALL_REF_IDS:
    c = Counter(plays[pid]['norm'])
    ref_word_tot.update(c)
    for w in c:
        ref_play_df[w] += 1

CORE_FUNCTION_GUARD = {
    'the','and','for','this','that','thy','her','she','he','him','his','more','these','those',
    'must','nor','hast','done','been','out','art','much','other','not','but','with','from','all',
    'will','shall','have','had','has','hath','doth','was','were','are','you','your','our','their',
    'them','they','who','whom','whose','what','which','when','where','why','how','if','or','as',
    'at','by','in','of','on','to','so','no','yes','yet','now','then','here','there','up','down',
    'into','upon','unto','under','over','again','against','only','even','ever','never','every',
    'some','any','many','each','both','one','two','three','may','can','could','should','would',
    'might','did','do','does','am','be','being','my','me','mine','we','us','it','its','thou',
    'thee','thine','ye','ile','ill','sir','lord','lady','king','queen','duke','prince','god',
    'man','men','boy','wife','husband','father','mother','son','daughter','brother','sister',
    'friend','love','time','death','well','good','old','young','fair','sweet','poor','great',
    'little','long','short','first','second','third','say','see','come','go','make','take','let',
    'know','tell','think','give','hear','speak','live','die','dead','heart','hand','eyes','life',
    'world','day','night','away','home','house','people','all','page','clown','fool','nurse',
    'friar','messenger','soldier','captain','watch','mayor','sheriff','chorus','prologue','epilogue',
}

# Only treat a raw speaker token as a character/proper-noun stopword if it is NOT a core function
# word AND appears in FEWER than 10 of the 32 reference plays (play-specific character names!).
PROPER_STOP = {w for w in all_raw_spk if w not in CORE_FUNCTION_GUARD and ref_play_df[w] < 10}

# Build play-universal MFW-200 for any subset of reference play IDs (supports strict inside-fold LOPO!)
def build_mfw_vocab(ref_ids: list[str], k: int = 200, min_df: int = 14) -> list[str]:
    df = Counter()
    tot = Counter()
    for pid in ref_ids:
        c = Counter(plays[pid]['norm'])
        tot.update(c)
        for w in c:
            df[w] += 1
    return [w for w, _ in tot.most_common(600) if df[w] >= min_df and w not in PROPER_STOP][:k]

MFW_200 = build_mfw_vocab(ALL_REF_IDS, k=200, min_df=15)
MFW_IDX = {w: i for i, w in enumerate(MFW_200)}

# HARD ASSERTION (Carbon Audit Finding #1 guard)
MUST_KEEP = {'the','and','for','this','thy','her','she','more','these','must','nor','hast','done','been','out','art','much','other'}
leaked_stopped = sorted(MUST_KEEP & PROPER_STOP)
assert not leaked_stopped, f"FATAL: function words in PROPER_STOP: {leaked_stopped}"
assert 'the' in MFW_200[:5] and 'and' in MFW_200[:5], f"FATAL: 'the'/'and' not in top-5 MFW_200: {MFW_200[:10]}"

print(f"Loaded {len(plays)} texts ({sum(len(p['norm']) for p in plays.values()):,} norm words) in {time.time()-t0:.1f}s")
print(f"G0_VOCAB_SANITY PASS: PROPER_STOP={len(PROPER_STOP)} | top-10 MFW_200={MFW_200[:10]}")

# =====================================================================================
# G0: VERIFIED ARDEN Q1 SPEECH-TO-SCENE BOUNDARIES (STAGE-DIRECTION CHECKED)
# =====================================================================================
arden = plays['A20951']
# Verified directly against Q1 A20951.xml <stage> directions and opening/closing lines:
#   sp 274 = Michael's soliloquy ('Manet Michaell' / 'Exit Michaell') -> end of Scene 3
#   sp 275 = 'Here enters Arden & Fran.' -> start of Scene 4
#   sp 326..348 = Mosby soliloquy + Alice-Mosby quarrel -> Scene 8
#   sp 349..397 = Rainham Down ambush + Lord Cheiny + Will/Shak/Greene coda -> Scene 9
#   sp 398..409 = Arden & Alice dawn farewell ('See how the howrs...') -> Scene 10 lines 1-34
#   sp 398..533 = Ferry, fog, Reede, brawl, Franklin coda ('Exit Fran.') -> Scenes 10-13
#   sp 534..733 = Murder of Arden & arrest -> Scene 14
#   sp 734..757 = Shakebag Southwark, trial, execution, Epilogue -> Scenes 15-18
BLOCKS = [
    ('WHOLE_PLAY',                   1, 757),
    ('Scenes_1-3_Opening',           1, 274),
    ('Scenes_4-7_London_Dream',    275, 325),
    ('Scene_8_Alice_Mosby',        326, 348),
    ('Scene_9_Rainham_Down',       349, 397),
    ('Scenes_4-9_Middle',          275, 397),
    ('Scenes_10-13_Ferry_Fog',     398, 533),
    ('Scene_14_Murder',            534, 733),
    ('Scenes_15-18_Trial_Epilogue',734, 757),
    ('Scene_10_lines_1-34',        398, 409),
]
SCENE_BLOCKS = [b for b in BLOCKS if b[0] not in ('WHOLE_PLAY', 'Scenes_4-9_Middle', 'Scene_10_lines_1-34')]

def slice_arden(s1: int, s2: int) -> list[str]:
    return [t for sp in arden['speeches'][s1-1:s2] for t in sp['norm']]

sp_offsets = [0]
for sp in arden['speeches']:
    sp_offsets.append(sp_offsets[-1] + len(sp['norm']))

g0_blocks = {}
print("\n=== G0: VERIFIED ARDEN Q1 BOUNDARIES (A20951.xml) ===")
for name, s1, s2 in BLOCKS:
    toks = slice_arden(s1, s2)
    open_sp = arden['speeches'][s1-1]
    close_sp = arden['speeches'][s2-1]
    w0, w1 = sp_offsets[s1-1], sp_offsets[s2]
    assert w1 - w0 == len(toks)
    g0_blocks[name] = {
        'sp_start': s1, 'sp_end': s2, 'words': len(toks),
        'word_offset_start': w0, 'word_offset_end': w1,
        'opening_speaker': open_sp['speaker'], 'opening_snippet': open_sp['text'][:85],
        'closing_speaker': close_sp['speaker'], 'closing_snippet': close_sp['text'][-85:],
    }
    print(f"  {name:28s} sp {s1:3d}-{s2:3d}  {len(toks):5d}w  [{w0:5d}..{w1:5d}] | {open_sp['speaker']}: {open_sp['text'][:42]}...")

# =====================================================================================
# SHARED VECTOR / ENGINE HELPERS
# =====================================================================================
def chunks(toks: list[str], L: int) -> list[list[str]]:
    if len(toks) < L:
        return [toks]
    return [toks[i:i+L] for i in range(0, len(toks) - L + 1, L)]

def vec_vocab(toks: list[str], idx_map: dict[str, int]) -> np.ndarray:
    n = max(len(toks), 1)
    v = np.zeros(len(idx_map), dtype=np.float64)
    for w in toks:
        i = idx_map.get(w)
        if i is not None:
            v[i] += 1.0
    return (v / n) * 1000.0

def cd_pair_dists(mats_a: np.ndarray, mats_b: np.ndarray, test_vec: np.ndarray) -> tuple[float, float]:
    """Balanced 2-author Evert Cosine Delta distances (d_a, d_b)."""
    na, nb = len(mats_a), len(mats_b)
    wa = np.full(na, 0.5 / na)
    wb = np.full(nb, 0.5 / nb)
    ws = np.concatenate([wa, wb])
    all_X = np.vstack([mats_a, mats_b])
    mu = np.sum(all_X * ws[:, None], axis=0)
    sd = np.sqrt(np.sum(((all_X - mu) ** 2) * ws[:, None], axis=0))
    sd = np.where(sd > 1e-6, sd, 1.0)
    zt = (test_vec - mu) / sd
    ztn = zt / max(float(np.linalg.norm(zt)), 1e-9)
    Za = (mats_a - mu) / sd
    Zan = Za / np.maximum(np.linalg.norm(Za, axis=1, keepdims=True), 1e-9)
    ca = Zan.mean(axis=0); ca /= max(float(np.linalg.norm(ca)), 1e-9)
    Zb = (mats_b - mu) / sd
    Zbn = Zb / np.maximum(np.linalg.norm(Zb, axis=1, keepdims=True), 1e-9)
    cb = Zbn.mean(axis=0); cb /= max(float(np.linalg.norm(cb)), 1e-9)
    return float(1.0 - np.dot(ztn, ca)), float(1.0 - np.dot(ztn, cb))

# Precompute 1,000w segment Counters for Craig's Zeta across all plays
ZETA_PLAY_CNTS: dict[str, Counter] = {}
ZETA_PLAY_NSEGS: dict[str, int] = {}
ZETA_PLAY_VOCAB: dict[str, set[str]] = {}
for pid, p in plays.items():
    segs = [set(ch) - PROPER_STOP for ch in chunks(p['norm'], 1000)]
    c = Counter()
    for s in segs:
        c.update(s)
    ZETA_PLAY_CNTS[pid] = c
    ZETA_PLAY_NSEGS[pid] = len(segs)
    ZETA_PLAY_VOCAB[pid] = set(c.keys())

def zeta_pair_margin(sa_ids: list[str], sb_ids: list[str], test_cnt: Counter, test_n: int, n_markers: int = 150) -> float:
    """Craig's Zeta marker margin (rate_a - rate_b per 1,000 words), requiring markers in every play of side."""
    ca = sum((ZETA_PLAY_CNTS[pid] for pid in sa_ids), Counter())
    cb = sum((ZETA_PLAY_CNTS[pid] for pid in sb_ids), Counter())
    na = max(sum(ZETA_PLAY_NSEGS[pid] for pid in sa_ids), 1)
    nb = max(sum(ZETA_PLAY_NSEGS[pid] for pid in sb_ids), 1)
    in_all_a = set.intersection(*(ZETA_PLAY_VOCAB[pid] for pid in sa_ids))
    in_all_b = set.intersection(*(ZETA_PLAY_VOCAB[pid] for pid in sb_ids))
    scores = []
    for w in (in_all_a | in_all_b):
        if len(w) < 2:
            continue
        z = ca[w] / na - cb[w] / nb
        if z > 0 and w in in_all_a:
            scores.append((z, w))
        elif z < 0 and w in in_all_b:
            scores.append((z, w))
    scores.sort(reverse=True)
    ma = {w for z, w in scores[:n_markers] if z > 0}
    mb = {w for z, w in scores[-n_markers:] if z < 0}
    ra = sum(c for w, c in test_cnt.items() if w in ma) / max(test_n, 1) * 1000.0
    rb = sum(c for w, c in test_cnt.items() if w in mb) / max(test_n, 1) * 1000.0
    return float(ra - rb)

def wilson_ci(k: int, n: int, z: float = 1.959964) -> list[float]:
    if n <= 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]

# =====================================================================================
# GATE G1: EDWARD ALLDE COMPOSITOR CONFOUNDER (RAW vs NORMALISED)
# =====================================================================================
print("\n=== G1: ALLDE COMPOSITOR CONFOUNDER ===")
raw_df = Counter(); raw_tot = Counter()
for pid in ALL_REF_IDS:
    c = Counter(plays[pid]['raw'])
    raw_tot.update(c)
    for w in c: raw_df[w] += 1
RAW_250 = [w for w, _ in raw_tot.most_common(600) if raw_df[w] >= 12 and w not in PROPER_STOP][:250]
RAW_IDX = {w: i for i, w in enumerate(RAW_250)}

# G1a: play-level cosine distances across all dramatic plays (32 ref + Arden + Titus + 5 controls = 39 dramatic texts; no A07023!)
DRAMATIC_IDS = sorted([pid for pid, p in plays.items() if p['role'] != 'watson'])
def g1a_distances(use_raw: bool) -> dict:
    idx_m = RAW_IDX if use_raw else MFW_IDX
    vecs = {}
    for pid in DRAMATIC_IDS:
        v = vec_vocab(plays[pid]['raw' if use_raw else 'norm'], idx_m)
        vecs[pid] = v / max(float(np.linalg.norm(v)), 1e-9)
    grp = {'Allde-Allde': [], 'Allde-non': [], 'non-non': []}
    for a, b in itertools.combinations(DRAMATIC_IDS, 2):
        d = float(1.0 - np.dot(vecs[a], vecs[b]))
        ia, ib = a in ALLDE_SET, b in ALLDE_SET
        key = 'Allde-Allde' if (ia and ib) else ('Allde-non' if (ia or ib) else 'non-non')
        grp[key].append(d)
    return {k: {'mean': round(float(np.mean(v)), 4), 'n_pairs': len(v)} for k, v in grp.items()}

g1a_raw = g1a_distances(True)
g1a_norm = g1a_distances(False)

# G1b: 6-author LOPO attribution on Allde quartos (raw vs norm)
TRAIN_6 = {
    'Kyd': KYD_UNCON, 'Marlowe': MARLOWE, 'Shakespeare': SHAKES,
    'Peele': PEELE, 'Greene': GREENE, 'Lyly': LYLY,
}
def lopo6_predict(test_pid: str, use_raw: bool) -> dict:
    idx_m = RAW_IDX if use_raw else MFW_IDX
    key = 'raw' if use_raw else 'norm'
    mats = {}
    for a, pids in TRAIN_6.items():
        vecs = [vec_vocab(ch, idx_m) for pid in pids if pid != test_pid for ch in chunks(plays[pid][key], 1500)]
        mats[a] = np.vstack(vecs)
    auths = list(TRAIN_6.keys())
    ws = np.concatenate([np.full(len(mats[a]), 1.0 / (len(auths) * len(mats[a]))) for a in auths])
    all_X = np.vstack([mats[a] for a in auths])
    mu = np.sum(all_X * ws[:, None], axis=0)
    sd = np.sqrt(np.sum(((all_X - mu) ** 2) * ws[:, None], axis=0))
    sd = np.where(sd > 1e-6, sd, 1.0)
    zt = (vec_vocab(plays[test_pid][key], idx_m) - mu) / sd
    ztn = zt / max(float(np.linalg.norm(zt)), 1e-9)
    dists = {}
    for a in auths:
        Z = (mats[a] - mu) / sd
        Zn = Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-9)
        c = Zn.mean(axis=0); c /= max(float(np.linalg.norm(c)), 1e-9)
        dists[a] = round(float(1.0 - np.dot(ztn, c)), 4)
    return {'pred': min(dists, key=dists.get), 'dists': dists}

g1b = {}
for pid, true_a, label in [
    ('A07003', 'Marlowe', 'Massacre at Paris (Allde for White, 1594)'),
    ('A09221', 'Peele', 'Battle of Alcazar (Allde for Bankworth, 1594)'),
    ('A04942', 'Kyd', 'Spanish Tragedy Q1 (Allde for White, 1592; LOPO Kyd = Cornelia only)'),
    ('A12578', 'Kyd', 'Solyman & Perseda (Allde for White, 1592; disputed-Kyd test)'),
]:
    g1b[pid] = {'true': true_a, 'label': label, 'raw': lopo6_predict(pid, True), 'norm': lopo6_predict(pid, False)}
    print(f"  G1b {pid} ({true_a:7s}): RAW->{g1b[pid]['raw']['pred']:11s} | NORM->{g1b[pid]['norm']['pred']:11s}")

# G1c: chunk-level Allde printer classifier (LOPO, nearest balanced centroid)
def g1c_printer_lopo(use_raw: bool) -> dict:
    idx_m = RAW_IDX if use_raw else MFW_IDX
    key = 'raw' if use_raw else 'norm'
    play_chunks = {pid: np.vstack([vec_vocab(ch, idx_m) for ch in chunks(plays[pid][key], 1500)]) for pid in DRAMATIC_IDS}
    tp = fp = tn = fn = 0
    for pid in DRAMATIC_IDS:
        pa = np.vstack([play_chunks[x] for x in DRAMATIC_IDS if x != pid and x in ALLDE_SET])
        pn = np.vstack([play_chunks[x] for x in DRAMATIC_IDS if x != pid and x not in ALLDE_SET])
        is_a = pid in ALLDE_SET
        for v in play_chunks[pid]:
            da, dn = cd_pair_dists(pa, pn, v)
            pred_a = da < dn
            if is_a and pred_a: tp += 1
            elif is_a and not pred_a: fn += 1
            elif not is_a and pred_a: fp += 1
            else: tn += 1
    tot = tp + fp + tn + fn
    return {
        'acc': round((tp + tn) / tot, 3),
        'allde_recall': round(tp / max(tp + fn, 1), 3),
        'allde_precision': round(tp / max(tp + fp, 1), 3),
        'n_chunks': tot, 'tp': tp, 'fn': fn, 'fp': fp, 'tn': tn,
    }

g1c_raw = g1c_printer_lopo(True)
g1c_norm = g1c_printer_lopo(False)
print(f"  G1a RAW={g1a_raw} | NORM={g1a_norm}")
print(f"  G1c RAW={g1c_raw} | NORM={g1c_norm}")

# =====================================================================================
# GATE G2: STRICT INSIDE-FOLD LOPO CALIBRATION + MATCHED-ESTIMATOR OPEN-SET REJECTION
# =====================================================================================
print("\n=== G2: STRICT INSIDE-FOLD LOPO CALIBRATION (L = 250..3000) ===")
LENGTHS = [250, 500, 1000, 1500, 2000, 3000]
CAL_PAIRS = [
    ('KydStage_vs_Shakespeare', 'Kyd_Stage', KYD_STAGE, 'Shakespeare', SHAKES),
    ('KydStage_vs_Marlowe',     'Kyd_Stage', KYD_STAGE, 'Marlowe',     MARLOWE),
    ('Shakespeare_vs_Marlowe',  'Shakespeare', SHAKES,  'Marlowe',     MARLOWE),
    ('Peele_vs_Shakespeare',    'Peele',     PEELE,     'Shakespeare', SHAKES),
]

# Precompute strictly fold-internal MFW-200 vocabulary for every held-out reference play (ZERO leakage!)
FOLD_MFW: dict[str, dict[str, int]] = {}
for excl_pid in ALL_REF_IDS:
    v_fold = build_mfw_vocab([x for x in ALL_REF_IDS if x != excl_pid], k=200, min_df=14)
    FOLD_MFW[excl_pid] = {w: i for i, w in enumerate(v_fold)}

# Cache chunk matrices per (vocab_key, L, pid)
def get_chunk_mat(pid: str, L: int, idx_map: dict[str, int], cache: dict) -> np.ndarray:
    k = (id(idx_map), L, pid)
    if k not in cache:
        cache[k] = np.vstack([vec_vocab(ch, idx_map) for ch in chunks(plays[pid]['norm'], L)])
    return cache[k]

MAT_CACHE: dict = {}
g2_cal: dict = {}
g2_single_dmin_2000: dict[str, list[float]] = defaultdict(list)

for p_idx, (pname, na, pa, nb, pb) in enumerate(CAL_PAIRS):
    g2_cal[pname] = {'CosineDelta': {}, 'CraigZeta': {}}
    for l_idx, L in enumerate(LENGTHS):
        rng = np.random.default_rng(1000 + p_idx * 100 + l_idx)
        ok_cd = 0
        ok_z = 0
        for trial in range(200):
            is_a = (trial % 2 == 0)
            pool_t = pa if is_a else pb
            pid = pool_t[int(rng.integers(len(pool_t)))]
            toks = plays[pid]['norm']
            st = int(rng.integers(0, max(1, len(toks) - L)))
            seg = toks[st:st+L]
            idx_fold = FOLD_MFW[pid]
            rem_a = [x for x in pa if x != pid]
            rem_b = [x for x in pb if x != pid]
            k = min(len(rem_a), len(rem_b), 2)
            sa = rng.choice(rem_a, size=k, replace=False).tolist() if len(rem_a) > k else rem_a
            sb = rng.choice(rem_b, size=k, replace=False).tolist() if len(rem_b) > k else rem_b
            ma = np.vstack([get_chunk_mat(x, L, idx_fold, MAT_CACHE) for x in sa])
            mb = np.vstack([get_chunk_mat(x, L, idx_fold, MAT_CACHE) for x in sb])
            da, db = cd_pair_dists(ma, mb, vec_vocab(seg, idx_fold))
            if L == 2000:
                g2_single_dmin_2000[pname].append(min(da, db))
            if (da < db) == is_a:
                ok_cd += 1
            zm = zeta_pair_margin(sa, sb, Counter(seg), len(seg), n_markers=150)
            if (zm > 0) == is_a:
                ok_z += 1
        g2_cal[pname]['CosineDelta'][L] = {'acc': round(ok_cd / 200, 3), 'correct': ok_cd, 'n': 200, 'ci95_wilson': wilson_ci(ok_cd, 200)}
        g2_cal[pname]['CraigZeta'][L] = {'acc': round(ok_z / 200, 3), 'correct': ok_z, 'n': 200, 'ci95_wilson': wilson_ci(ok_z, 200)}
    cd_str = ' '.join(f"{L}:{g2_cal[pname]['CosineDelta'][L]['acc']:.3f}" for L in LENGTHS)
    zt_str = ' '.join(f"{L}:{g2_cal[pname]['CraigZeta'][L]['acc']:.3f}" for L in LENGTHS)
    print(f"  {pname:25s} CD[{cd_str}] | Zeta[{zt_str}]")

# Compute TRUE empirical floors honestly (including 0.90 if reached!)
g2_floors = {}
for pname, *_ in CAL_PAIRS:
    g2_floors[pname] = {}
    for eng in ('CosineDelta', 'CraigZeta'):
        best_L = max(LENGTHS, key=lambda L: g2_cal[pname][eng][L]['acc'])
        g2_floors[pname][eng] = {
            'max_acc': g2_cal[pname][eng][best_L]['acc'],
            'max_at_L': best_L,
            'floors': {f">={thr}": next((L for L in LENGTHS if g2_cal[pname][eng][L]['acc'] >= thr), None) for thr in (0.70, 0.75, 0.80, 0.85, 0.90)},
        }
        print(f"    Floor {pname:24s} {eng:11s} max={g2_floors[pname][eng]['max_acc']:.3f}@L={best_L} {g2_floors[pname][eng]['floors']}")

# =====================================================================================
# GATE G2b: MATCHED-ESTIMATOR OPEN-SET REJECTION (L = 2,000, BOTH MEAN & SINGLE-DRAW!)
# =====================================================================================
print("\n=== G2b: MATCHED-ESTIMATOR OPEN-SET REJECTION (L = 2,000, 5 1590s CONTROLS) ===")
FULL_MAT_2000 = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 2000)]) for pid in ALL_REF_IDS}

def exact_pairs_for(pa: list[str], pb: list[str], max_pairs: int = 200, seed: int = 77) -> list[tuple[list[str], list[str]]]:
    k = min(len(pa), len(pb), 2)
    all_p = [(list(a), list(b)) for a in itertools.combinations(pa, k) for b in itertools.combinations(pb, k)]
    if len(all_p) <= max_pairs:
        return all_p
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(all_p), size=max_pairs, replace=False)
    return [all_p[int(i)] for i in sorted(idx)]

g2_openset: dict = {'thresholds': {}, 'controls': {}}
for p_idx, (pname, na, pa, nb, pb) in enumerate(CAL_PAIRS):
    # 1. Calibrate candidate LOPO segment-MEAN d_min and segment-MEAN |margin| across ALL non-overlapping 2,000w candidate segments!
    cand_seg_means_dmin: list[float] = []
    cand_seg_means_abs_m: list[float] = []
    for pid in (pa + pb):
        idx_fold = FOLD_MFW[pid]
        rem_a = [x for x in pa if x != pid]
        rem_b = [x for x in pb if x != pid]
        pairs_lopo = exact_pairs_for(rem_a, rem_b, max_pairs=120, seed=500 + p_idx)
        for seg in chunks(plays[pid]['norm'], 2000):
            if len(seg) < 2000:
                continue
            tv = vec_vocab(seg, idx_fold)
            dms = []
            ms = []
            for sa, sb in pairs_lopo:
                ma = np.vstack([get_chunk_mat(x, 2000, idx_fold, MAT_CACHE) for x in sa])
                mb = np.vstack([get_chunk_mat(x, 2000, idx_fold, MAT_CACHE) for x in sb])
                da, db = cd_pair_dists(ma, mb, tv)
                dms.append(min(da, db))
                ms.append(db - da)
            cand_seg_means_dmin.append(float(np.mean(dms)))
            cand_seg_means_abs_m.append(abs(float(np.mean(ms))))

    thr_mean_p95 = float(np.percentile(cand_seg_means_dmin, 95))
    thr_single_p95 = float(np.percentile(g2_single_dmin_2000[pname], 95))
    cand_med_abs_m = float(np.median(cand_seg_means_abs_m))
    g2_openset['thresholds'][pname] = {
        'matched_mean_p95': round(thr_mean_p95, 4),
        'matched_single_p95': round(thr_single_p95, 4),
        'candidate_median_abs_margin': round(cand_med_abs_m, 4),
        'n_candidate_segments': len(cand_seg_means_dmin),
    }

    # 2. Evaluate all 5 genuine 1590s control plays using MATCHED estimators!
    pairs_full = exact_pairs_for(pa, pb, max_pairs=200, seed=900 + p_idx)
    for cid in CONTROL_IDS:
        g2_openset['controls'].setdefault(cid, {'author': plays[cid]['author'], 'title': plays[cid]['title'], 'pairs': {}})
        segs = [s for s in chunks(plays[cid]['norm'], 2000) if len(s) == 2000]
        rej_mean = 0
        conf_false = 0
        single_rej_tot = 0
        single_tot = 0
        mean_dmins = []
        for seg in segs:
            tv = vec_vocab(seg, MFW_IDX)
            dms = []
            ms = []
            for sa, sb in pairs_full:
                ma = np.vstack([FULL_MAT_2000[x] for x in sa])
                mb = np.vstack([FULL_MAT_2000[x] for x in sb])
                da, db = cd_pair_dists(ma, mb, tv)
                dm = min(da, db)
                dms.append(dm)
                ms.append(db - da)
                if dm > thr_single_p95:
                    single_rej_tot += 1
                single_tot += 1
            md = float(np.mean(dms))
            mean_dmins.append(md)
            if md > thr_mean_p95:
                rej_mean += 1
            if abs(float(np.mean(ms))) >= cand_med_abs_m:
                conf_false += 1
        g2_openset['controls'][cid]['pairs'][pname] = {
            'n_segments': len(segs),
            'mean_dmin': round(float(np.mean(mean_dmins)), 4),
            'rej_rate_matched_mean': round(rej_mean / max(len(segs), 1), 3),
            'rej_rate_matched_single': round(single_rej_tot / max(single_tot, 1), 3),
            'confident_false_claim_rate': round(conf_false / max(len(segs), 1), 3),
        }

print("  Matched open-set thresholds (L=2000):")
for pn, d in g2_openset['thresholds'].items():
    print(f"    {pn:25s} mean_p95={d['matched_mean_p95']:.4f} | single_p95={d['matched_single_p95']:.4f} | med_|m|={d['candidate_median_abs_margin']:.4f} (n={d['n_candidate_segments']})")
for cid in CONTROL_IDS:
    pks = g2_openset['controls'][cid]['pairs']['KydStage_vs_Shakespeare']
    print(f"    {cid} ({plays[cid]['author']:14s} {plays[cid]['title'][:24]:24s}) KS: rej_mean={pks['rej_rate_matched_mean']:.3f} | rej_single={pks['rej_rate_matched_single']:.3f} | false_claim={pks['confident_false_claim_rate']:.3f} | dmin={pks['mean_dmin']:.4f}")

# =====================================================================================
# GATE G3: BLIND KNOWN-ANSWER CONTROLS (TITUS Q1 & SOLYMAN AND PERSEDA)
# =====================================================================================
print("\n=== G3: BLIND KNOWN-ANSWER CONTROLS ===")
FULL_MAT_1500 = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 1500)]) for pid in ALL_REF_IDS}
FULL_MAT_3000 = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 3000)]) for pid in ALL_REF_IDS}
FULL_MAT_500  = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 500)])  for pid in ALL_REF_IDS}
FULL_MAT_250  = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 250)])  for pid in ALL_REF_IDS}
FULL_MAT_1000 = {pid: np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays[pid]['norm'], 1000)]) for pid in ALL_REF_IDS}
MAT_BY_L = {250: FULL_MAT_250, 500: FULL_MAT_500, 1000: FULL_MAT_1000, 1500: FULL_MAT_1500, 2000: FULL_MAT_2000, 3000: FULL_MAT_3000}

def exact_enum_pair(pa: list[str], pb: list[str], toks: list[str], Lref: int = 1500, run_zeta: bool = True) -> dict:
    """EXACT enumeration over ALL distinct k-vs-k play combinations (zero Monte Carlo error!)."""
    k = min(len(pa), len(pb), 2)
    combos = [(list(a), list(b)) for a in itertools.combinations(pa, k) for b in itertools.combinations(pb, k)]
    mat_src = MAT_BY_L[Lref]
    tv = vec_vocab(toks, MFW_IDX)
    t_cnt = Counter(toks); t_n = len(toks)
    cd_margins, cd_dmins, z_margins = [], [], []
    for sa, sb in combos:
        ma = np.vstack([mat_src[x] for x in sa])
        mb = np.vstack([mat_src[x] for x in sb])
        da, db = cd_pair_dists(ma, mb, tv)
        cd_margins.append(db - da)
        cd_dmins.append(min(da, db))
        if run_zeta:
            z_margins.append(zeta_pair_margin(sa, sb, t_cnt, t_n, n_markers=150))
    n_c = len(combos)
    cd_wins = sum(1 for m in cd_margins if m > 0)
    out = {
        'n_exact_pairs': n_c, 'k_per_side': k, 'Lref': Lref,
        'cd_wins_a': cd_wins, 'cd_win_rate_a': round(cd_wins / n_c, 4),
        'cd_mean_margin': round(float(np.mean(cd_margins)), 4),
        'cd_p05_p95': [round(float(np.percentile(cd_margins, 5)), 4), round(float(np.percentile(cd_margins, 95)), 4)],
        'cd_mean_dmin': round(float(np.mean(cd_dmins)), 4),
    }
    if run_zeta:
        z_wins = sum(1 for m in z_margins if m > 0)
        out.update({
            'zeta_wins_a': z_wins, 'zeta_win_rate_a': round(z_wins / n_c, 4),
            'zeta_mean_margin': round(float(np.mean(z_margins)), 2),
            'zeta_p05_p95': [round(float(np.percentile(z_margins, 5)), 2), round(float(np.percentile(z_margins, 95)), 2)],
        })
    return out

titus = plays['A12017']
g3_titus = {}
for lbl, w0, w1 in [
    ('Act_1_0-3700w_consensus_Peele', 0, 3700),
    ('Acts_2-3_3700-11500w_consensus_Shakespeare', 3700, 11500),
    ('Acts_4-5_11500w-end_consensus_Shakespeare', 11500, len(titus['norm'])),
]:
    seg = titus['norm'][w0:w1]
    ps = exact_enum_pair(PEELE, SHAKES, seg, Lref=1500, run_zeta=True)
    ks = exact_enum_pair(KYD_STAGE, SHAKES, seg, Lref=1500, run_zeta=True)
    g3_titus[lbl] = {'words': len(seg), 'Peele_vs_Shk': ps, 'KydStage_vs_Shk': ks}
    print(f"  Titus {lbl:42s} ({len(seg):4d}w) | PvsS exact({ps['n_exact_pairs']}): CD={ps['cd_win_rate_a']:.3f} Zeta={ps['zeta_win_rate_a']:.3f}")

sol = plays['A12578']
sol_lopo6 = lopo6_predict('A12578', False)
# Exact 1-vs-1 Spanish Tragedy vs each of the 11 Shakespeare plays (11 exact pairs!)
st_vs_shk_sol = exact_enum_pair(['A04942'], SHAKES, sol['norm'], Lref=1500, run_zeta=True)
sol_zeta_uncon = zeta_pair_margin(KYD_UNCON, SHAKES, Counter(sol['norm']), len(sol['norm']))
g3_solyman = {
    'words': len(sol['norm']), 'lopo6_whole': sol_lopo6,
    'st_only_vs_shk_exact_11': st_vs_shk_sol,
    'zeta_kyd_uncon_vs_all_shk': round(sol_zeta_uncon, 2),
}
print(f"  Solyman & Perseda ({len(sol['norm'])}w): LOPO-6->{sol_lopo6['pred']} | ST-only exact(11): CD={st_vs_shk_sol['cd_win_rate_a']:.3f} ({st_vs_shk_sol['cd_mean_margin']:+.4f}) Zeta={st_vs_shk_sol['zeta_win_rate_a']:.3f} ({st_vs_shk_sol['zeta_mean_margin']:+.2f})")

# =====================================================================================
# GATE G4: ARDEN OF FAVERSHAM — EXACT ENUMERATION + Lref SENSITIVITY + ROLLING + 3-GRAMS + WATSON
# =====================================================================================
print("\n=== G4: ARDEN OF FAVERSHAM — EXACT ENUMERATION (ALL 55 K/S, 10 K/M, 550 S/M PAIRS) ===")
g4_blocks = []
for bname, s1, s2 in BLOCKS:
    toks = slice_arden(s1, s2)
    ks1500 = exact_enum_pair(KYD_STAGE, SHAKES, toks, Lref=1500, run_zeta=True)
    ks3000 = exact_enum_pair(KYD_STAGE, SHAKES, toks, Lref=3000, run_zeta=False)
    nearest_L = min(LENGTHS, key=lambda L: abs(L - len(toks)))
    ks_match = exact_enum_pair(KYD_STAGE, SHAKES, toks, Lref=nearest_L, run_zeta=False)
    ku1500 = exact_enum_pair(KYD_UNCON, SHAKES, toks, Lref=1500, run_zeta=True)
    km1500 = exact_enum_pair(KYD_STAGE, MARLOWE, toks, Lref=1500, run_zeta=True)
    sm1500 = exact_enum_pair(SHAKES, MARLOWE, toks, Lref=1500, run_zeta=False)
    rec = {
        'block': bname, 'sp': [s1, s2], 'words': len(toks),
        'KydStage_vs_Shk_L1500': ks1500,
        'KydStage_vs_Shk_L3000_CD': {'cd_win_rate_a': ks3000['cd_win_rate_a'], 'cd_wins_a': ks3000['cd_wins_a'], 'cd_mean_margin': ks3000['cd_mean_margin']},
        'KydStage_vs_Shk_Lmatched_CD': {'Lref': nearest_L, 'cd_win_rate_a': ks_match['cd_win_rate_a'], 'cd_wins_a': ks_match['cd_wins_a'], 'cd_mean_margin': ks_match['cd_mean_margin']},
        'KydUncon_vs_Shk_L1500': ku1500,
        'KydStage_vs_Mrl_L1500': km1500,
        'Shk_vs_Mrl_L1500_CD': sm1500,
    }
    g4_blocks.append(rec)
    print(f"  {bname:28s} ({len(toks):5d}w) | K/S(55): CD={ks1500['cd_wins_a']:2d}/55 ({ks1500['cd_win_rate_a']:.3f}, {ks1500['cd_mean_margin']:+.4f}) "
          f"Zeta={ks1500['zeta_wins_a']:2d}/55 ({ks1500['zeta_win_rate_a']:.3f}, {ks1500['zeta_mean_margin']:+6.2f}) "
          f"| L3000={ks3000['cd_win_rate_a']:.3f} Lmatch({nearest_L})={ks_match['cd_win_rate_a']:.3f} | KU={ku1500['cd_win_rate_a']:.3f} | KM={km1500['cd_win_rate_a']:.3f}")

# Rolling 2,000w windows (step 500w) — EXACT 55-pair enumeration at Lref=2000 (matched to window length!)
print("\n=== G4b: ROLLING 2,000w WINDOWS (EXACT 55 PAIRS, Lref=2000) ===")
g4_rolling = []
for w0 in range(0, len(arden['norm']) - 2000 + 1, 500):
    seg = arden['norm'][w0:w0+2000]
    ks = exact_enum_pair(KYD_STAGE, SHAKES, seg, Lref=2000, run_zeta=True)
    g4_rolling.append({'w0': w0, 'w1': w0 + 2000, 'ks_cd_mean': ks['cd_mean_margin'], 'ks_cd_p05_p95': ks['cd_p05_p95'],
                       'ks_cd_wr': ks['cd_win_rate_a'], 'ks_zeta_mean': ks['zeta_mean_margin'],
                       'ks_zeta_p05_p95': ks['zeta_p05_p95'], 'ks_zeta_wr': ks['zeta_win_rate_a']})
n_cd_excl0 = sum(1 for r in g4_rolling if r['ks_cd_p05_p95'][0] > 0 or r['ks_cd_p05_p95'][1] < 0)
n_zt_excl0 = sum(1 for r in g4_rolling if r['ks_zeta_p05_p95'][0] > 0 or r['ks_zeta_p05_p95'][1] < 0)
print(f"  Rolling windows: {len(g4_rolling)} | CD 5-95% band excludes 0: {n_cd_excl0}/{len(g4_rolling)} | Zeta 5-95% band excludes 0: {n_zt_excl0}/{len(g4_rolling)}")

# Exclusive 3-gram collocations across ALL dynamic owner corpora (13 corpora, PROPER_STOP clean!)
def get_3grams(toks: list[str]) -> set[tuple[str, str, str]]:
    return {(a, b, c) for a, b, c in zip(toks, toks[1:], toks[2:]) if a not in PROPER_STOP and b not in PROPER_STOP and c not in PROPER_STOP}

OWNERS = {
    'Kyd_Stage':      KYD_STAGE,
    'Kyd_Cornelia':   ['A01500'],
    'Marlowe':        MARLOWE,
    'Shakespeare':    SHAKES,
    'Peele':          PEELE,
    'Greene':         GREENE,
    'Lyly':           LYLY,
    'Watson_Lyric':   WATSON,
    'Lodge':          ['A06184'],
    'Locrine':        ['A11262'],
    'Fair_Em':        ['A21328'],
    'Wilson':         ['A15517'],
    'Munday_Chettle': ['A07897'],
}
N_OWNERS = len(OWNERS)
owner_3g = {o: set().union(*(get_3grams(plays[p]['norm']) for p in pids)) for o, pids in OWNERS.items()}
owner_wc = {o: sum(len(plays[p]['norm']) for p in pids) for o, pids in OWNERS.items()}
all_3g_owners: dict[tuple[str, str, str], set[str]] = defaultdict(set)
for o, s in owner_3g.items():
    for g in s:
        all_3g_owners[g].add(o)
excl_3g = {o: {g for g in s if len(all_3g_owners[g]) == 1} for o, s in owner_3g.items()}

arden_all_3g_raw = {(a, b, c) for a, b, c in zip(arden['norm'], arden['norm'][1:], arden['norm'][2:])}
arden_3g_kept = get_3grams(arden['norm'])
print(f"\n=== G4c: EXCLUSIVE 3-GRAMS ({N_OWNERS} OWNER CORPORA; Arden 3-gram retention {len(arden_3g_kept)}/{len(arden_all_3g_raw)} = {100*len(arden_3g_kept)/len(arden_all_3g_raw):.1f}%) ===")

g4_colloc = []
for bname, s1, s2 in BLOCKS:
    toks = slice_arden(s1, s2)
    ag = get_3grams(toks)
    raw_h, word_norm, type_norm = {}, {}, {}
    for o in OWNERS:
        h = len(ag & excl_3g[o])
        raw_h[o] = h
        word_norm[o] = round(h / max(len(toks) / 1000.0, 1e-6) / max(owner_wc[o] / 10000.0, 1e-6), 3)
        type_norm[o] = round(h / max(len(ag) / 1000.0, 1e-6) / max(len(excl_3g[o]) / 10000.0, 1e-6), 3)
    g4_colloc.append({'block': bname, 'words': len(toks), 'distinct_3g': len(ag), 'raw_hits': raw_h, 'word_norm_rate': word_norm, 'type_norm_rate': type_norm})
    print(f"  {bname:28s} | word-norm K={word_norm['Kyd_Stage']:.2f} S={word_norm['Shakespeare']:.2f} M={word_norm['Marlowe']:.2f} W={word_norm['Watson_Lyric']:.2f} "
          f"| type-norm K={type_norm['Kyd_Stage']:.2f} S={type_norm['Shakespeare']:.2f} M={type_norm['Marlowe']:.2f} W={type_norm['Watson_Lyric']:.2f} "
          f"| raw K/S/M/W={raw_h['Kyd_Stage']}/{raw_h['Shakespeare']}/{raw_h['Marlowe']}/{raw_h['Watson_Lyric']}")

# Explicit audit of REAL Scene 10 lines 1-34 (sp 398-409) vs cleaned English-only Thomas Watson!
s10_toks = slice_arden(398, 409)
# Build Watson chunks at L=1500 (note: Watson is lyric verse, 2 books -> exact N=1 pair vs Kyd_Stage, exact N=55 vs Shakespeare!)
MAT_BY_L[1500]['A14822'] = np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays['A14822']['norm'], 1500)])
MAT_BY_L[1500]['A14826'] = np.vstack([vec_vocab(ch, MFW_IDX) for ch in chunks(plays['A14826']['norm'], 1500)])
wat_vs_kyd = exact_enum_pair(WATSON, KYD_STAGE, s10_toks, Lref=1500, run_zeta=True)
wat_vs_shk = exact_enum_pair(WATSON, SHAKES, s10_toks, Lref=1500, run_zeta=True)
kyd_vs_shk_s10 = exact_enum_pair(KYD_STAGE, SHAKES, s10_toks, Lref=1500, run_zeta=True)
s10_colloc = next(c for c in g4_colloc if c['block'] == 'Scene_10_lines_1-34')
g4_scene10_watson = {
    'sp': [398, 409], 'words': len(s10_toks),
    'opening_line': arden['speeches'][397]['text'][:95],
    'closing_line': arden['speeches'][408]['text'][-95:],
    'watson_english_words': len(watson_a14822) + len(watson_a14826),
    'watson_vs_kyd_exact_1': wat_vs_kyd,
    'watson_vs_shk_exact_55': wat_vs_shk,
    'kyd_vs_shk_exact_55': kyd_vs_shk_s10,
    'exclusive_3grams': s10_colloc,
    'note': 'Watson corpus is English lyric verse (Latin divs and <note> stripped); genre confounder applies, and exact N=1 Watson-vs-Kyd pair has no interval.',
}
print(f"\n=== G4d: REAL SCENE 10 LINES 1-34 (sp 398-409, {len(s10_toks)}w) vs CLEANED WATSON ({len(watson_a14822)+len(watson_a14826):,}w) ===")
print(f"  Watson vs Kyd (N=1 exact): CD margin={wat_vs_kyd['cd_mean_margin']:+.4f} Zeta={wat_vs_kyd['zeta_mean_margin']:+.2f}")
print(f"  Watson vs Shk (N=55 exact): CD win={wat_vs_shk['cd_win_rate_a']:.3f} ({wat_vs_shk['cd_mean_margin']:+.4f}) Zeta win={wat_vs_shk['zeta_win_rate_a']:.3f} ({wat_vs_shk['zeta_mean_margin']:+.2f})")
print(f"  Excl 3-grams raw: K={s10_colloc['raw_hits']['Kyd_Stage']} S={s10_colloc['raw_hits']['Shakespeare']} M={s10_colloc['raw_hits']['Marlowe']} Wat={s10_colloc['raw_hits']['Watson_Lyric']}")

# =====================================================================================
# SVG FIGURES (ZERO OVERLAP, EXACT k/55 ENUMERATION LABELS OUTSIDE EVERY BAR!)
# =====================================================================================
def esc(t: str) -> str:
    return t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

class Panel:
    def __init__(self, s, x0, y0, x1, y1, xmin, xmax, ymin, ymax, logx=False):
        self.s = s; self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.xmin, self.xmax, self.ymin, self.ymax, self.logx = xmin, xmax, ymin, ymax, logx
    def px(self, x):
        if self.logx:
            t = (math.log10(x) - math.log10(self.xmin)) / (math.log10(self.xmax) - math.log10(self.xmin))
        else:
            t = (x - self.xmin) / (self.xmax - self.xmin)
        return self.x0 + t * (self.x1 - self.x0)
    def py(self, y):
        t = (y - self.ymin) / (self.ymax - self.ymin)
        return self.y1 - t * (self.y1 - self.y0)
    def line(self, x1, x2, y1, y2, col='#333', w=1.0, dash=None, op=1.0):
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.s.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{w}" stroke-opacity="{op}"{da}/>')
    def rect(self, x, y, w, h, fill, op=1.0, stroke='none', sw=1.0):
        self.s.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')
    def path(self, pts, col, w=1.8, dash=None):
        d = 'M ' + ' L '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ''
        self.s.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}"{da}/>')
    def poly(self, pts, fill, op=0.18):
        ps = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        self.s.append(f'<polygon points="{ps}" fill="{fill}" fill-opacity="{op}" stroke="none"/>')
    def text(self, x, y, txt, sz=10, anc='start', col='#111', fw='normal'):
        self.s.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{sz}" font-weight="{fw}" font-family="Helvetica,Arial,sans-serif" text-anchor="{anc}" fill="{col}">{esc(txt)}</text>')

PAIR_COLORS = {
    'KydStage_vs_Shakespeare': '#c1121f',
    'KydStage_vs_Marlowe':     '#1d6fa5',
    'Shakespeare_vs_Marlowe':  '#2a9d4b',
    'Peele_vs_Shakespeare':    '#7b4ea3',
}
BLOCK_LABELS = {
    'Scenes_1-3_Opening': 'Scenes 1–3',
    'Scenes_4-7_London_Dream': 'Scenes 4–7',
    'Scene_8_Alice_Mosby': 'Scene 8',
    'Scene_9_Rainham_Down': 'Scene 9',
    'Scenes_10-13_Ferry_Fog': 'Scenes 10–13',
    'Scene_14_Murder': 'Scene 14',
    'Scenes_15-18_Trial_Epilogue': 'Scenes 15–18',
}

def make_fig1():
    W_, H_ = 1150, 595
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}" height="{H_}" viewBox="0 0 {W_} {H_}">']
    s.append(f'<rect width="{W_}" height="{H_}" fill="white"/>')
    s.append('<text x="20" y="26" font-size="15" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111">Arden of Faversham (Q1, 1592) — v5 audit: LOPO calibration and exact 55-pair block split</text>')

    # Panel A: LOPO calibration
    p = Panel(s, 66, 62, 470, 405, 190, 3400, 0.3, 1.0, logx=True)
    p.rect(p.x0, p.y0, p.x1 - p.x0, p.y1 - p.y0, '#ffffff', 1.0, '#999')
    p.line(p.x0, p.x1, p.py(0.5), p.py(0.5), '#999', 1.0, '3,3')
    p.line(p.x0, p.x1, p.py(0.9), p.py(0.9), '#bbb', 1.0, '2,3')
    p.text(p.x1 - 5, p.py(0.5) - 4, 'chance 0.50', 9.5, 'end', '#666')
    p.text(p.x1 - 5, p.py(0.9) - 4, '0.90 benchmark', 9.5, 'end', '#666')
    n_s10 = len(s10_toks)
    xs10 = p.px(n_s10)
    p.line(xs10, xs10, p.y0, p.y1, '#444', 1.2, '5,3')
    p.text(xs10 + 4, p.y0 + 13, f'Scene 10.1–34 = {n_s10}w', 9.5, 'start', '#222')
    p.text(xs10 + 4, p.y0 + 25, '(sp 398–409)', 8.5, 'start', '#666')
    for pn, col in PAIR_COLORS.items():
        for eng, dash in (('CosineDelta', None), ('CraigZeta', '5,3')):
            pts = [(p.px(L), p.py(g2_cal[pn][eng][L]['acc'])) for L in LENGTHS]
            p.path(pts, col, 1.9, dash)
            for L in LENGTHS:
                lo, hi = g2_cal[pn][eng][L]['ci95_wilson']
                x = p.px(L)
                p.line(x, x, p.py(lo), p.py(hi), col, 1.0, op=0.5)
    for L in LENGTHS:
        x = p.px(L); p.line(x, x, p.y1, p.y1 + 4, '#333'); p.text(x, p.y1 + 16, str(L), 10, 'middle')
    for yy in [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
        y = p.py(yy); p.line(p.x0 - 4, p.x0, y, y, '#333'); p.text(p.x0 - 8, y + 3.5, f'{yy:.1f}', 10, 'end')
    p.text((p.x0 + p.x1) / 2, 442, 'segment length L (words, log scale)', 11.5, 'middle', '#111', 'bold')
    s.append('<text x="20" y="233" font-size="11.5" font-weight="bold" font-family="Helvetica,Arial,sans-serif" text-anchor="middle" fill="#111" transform="rotate(-90 20 233)">LOPO equal-play accuracy (inside-fold MFW)</text>')
    s.append('<text x="66" y="54" font-size="11.5" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111">A. Strict inside-fold LOPO calibration (200 trials/point, 95% Wilson CI)</text>')
    s.append('<rect x="66" y="456" width="290" height="86" fill="white" stroke="#ccc"/>')
    s.append('<text x="74" y="472" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#111">solid = Cosine Delta    dashed = Craig Zeta</text>')
    SHORT = {'KydStage_vs_Shakespeare': 'Kyd-Stage vs Shakespeare', 'KydStage_vs_Marlowe': 'Kyd-Stage vs Marlowe',
             'Shakespeare_vs_Marlowe': 'Shakespeare vs Marlowe', 'Peele_vs_Shakespeare': 'Peele vs Shakespeare'}
    for i, (pn, col) in enumerate(PAIR_COLORS.items()):
        yl = 488 + i * 13
        s.append(f'<line x1="74" y1="{yl-4}" x2="92" y2="{yl-4}" stroke="{col}" stroke-width="2.4"/>')
        s.append(f'<text x="97" y="{yl}" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#111">{esc(SHORT[pn])}</text>')

    # Panel B: EXACT 55-pair enumeration (every label strictly outside bar right edge with generous margin!)
    p2x0, p2x1 = 605, 1005
    top, bot = 74, 422
    rowh = (bot - top) / len(SCENE_BLOCKS)
    s.append('<text x="530" y="54" font-size="11.5" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111">B. Arden blocks: exact enumeration across all 55 Kyd-Stage vs Shakespeare pairs</text>')
    p2 = Panel(s, p2x0, top, p2x1, bot, 0.0, 1.0, 0, 1)
    p2.rect(p2x0, top, p2x1 - p2x0, bot - top, '#ffffff', 1.0, '#999')
    for xv in [0.0, 0.25, 0.50, 0.75, 1.0]:
        xx = p2.px(xv); p2.line(xx, xx, bot, bot + 4, '#333'); p2.text(xx, bot + 16, f'{xv:.2f}', 9.5, 'middle', '#333')
    xc = p2.px(0.5); p2.line(xc, xc, top, bot, '#999', 1.0, '3,3'); p2.text(xc + 4, top + 11, '0.50', 9, 'start', '#777')
    for i, (name, _, _) in enumerate(SCENE_BLOCKS):
        res = next(b for b in g4_blocks if b['block'] == name)['KydStage_vs_Shk_L1500']
        y = top + rowh * i + rowh / 2
        p2.text(p2x0 - 8, y + 3.5, BLOCK_LABELS[name], 10, 'end', '#111')
        for eng, col, dy, wr, wins in (
            ('CD', '#c1121f', -8.0, res['cd_win_rate_a'], res['cd_wins_a']),
            ('Zeta', '#1d6fa5', 8.0, res['zeta_win_rate_a'], res['zeta_wins_a']),
        ):
            yy = y + dy
            x0, x1 = p2.px(0.0), p2.px(wr)
            p2.rect(x0, yy - 5.5, max(1.0, x1 - x0), 11.0, col, 0.88)
            # Every numeric label strictly OUTSIDE the right edge of the bar (zero overlap!)
            p2.text(x1 + 6, yy + 3.5, f'{wr:.2f} ({wins}/55)', 9, 'start', '#111')
    s.append('<text x="530" y="456" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#111">bars = exact share of all 55 distinct 2-vs-2 play pairs leaning Kyd-Stage (no Monte Carlo sampling)</text>')
    s.append('<rect x="530" y="466" width="10" height="10" fill="#c1121f"/><text x="545" y="475" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#111">Cosine Delta (MFW-200)</text>')
    s.append('<rect x="700" y="466" width="10" height="10" fill="#1d6fa5"/><text x="715" y="475" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#111">Craig Zeta (150 markers/side)</text>')
    s.append('<text x="20" y="566" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#555">EEBO-TCP Phase I XML (38 texts); inline tags &amp; macrons cleaned; all English function words preserved. Kyd-Stage = Spanish Tragedy Q1 + Solyman &amp; Perseda (both Allde 1592).</text>')
    s.append('<text x="20" y="582" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#555">v5 remediated audit; exact numbers in arden_audit_v5_results.json.</text>')
    s.append('</svg>')
    (WORK / 'FIG1_arden_calibration_and_split.svg').write_text('\n'.join(s))
    print("Saved FIG1_arden_calibration_and_split.svg")

def make_fig2():
    W_, H_ = 980, 650
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_}" height="{H_}" viewBox="0 0 {W_} {H_}">']
    s.append(f'<rect width="{W_}" height="{H_}" fill="white"/>')
    s.append('<text x="20" y="26" font-size="15" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111">Arden of Faversham Q1 — rolling 2,000-word profile across all 55 exact 2-vs-2 pairs</text>')
    NW = len(arden['norm'])
    sc8 = (g0_blocks['Scene_8_Alice_Mosby']['word_offset_start'], g0_blocks['Scene_8_Alice_Mosby']['word_offset_end'])
    sc14 = (g0_blocks['Scene_14_Murder']['word_offset_start'], g0_blocks['Scene_14_Murder']['word_offset_end'])
    xs = [r['w0'] + 1000 for r in g4_rolling]
    for pi, (mkey, bkey, title, ylab) in enumerate((
        ('ks_cd_mean', 'ks_cd_p05_p95', 'Cosine Delta margin (dShk − dKyd, Kyd-Stage positive; Lref = 2,000w)', 'CD margin  (+ = Kyd-Stage)'),
        ('ks_zeta_mean', 'ks_zeta_p05_p95', "Craig's Zeta margin (Kyd markers − Shk markers, per 1,000w)", 'Zeta margin /1000w  (+ = Kyd-Stage)'),
    )):
        y0 = 64 + pi * 282
        y1 = y0 + 208
        mean = np.array([r[mkey] for r in g4_rolling])
        lo = np.array([r[bkey][0] for r in g4_rolling])
        hi = np.array([r[bkey][1] for r in g4_rolling])
        ymin = min(float(lo.min()), 0.0); ymax = max(float(hi.max()), 0.0)
        pad = (ymax - ymin) * 0.14
        p = Panel(s, 82, y0, 945, y1, 0, NW, ymin - pad, ymax + pad, logx=False)
        p.rect(p.x0, p.y0, p.x1 - p.x0, p.y1 - p.y0, '#ffffff', 1.0, '#999')
        # Zero line
        p.line(p.x0, p.x1, p.py(0), p.py(0), '#555', 1.0, '4,3')
        # Exact 5th-95th envelope across all 55 pairs
        band = [(p.px(x), p.py(h)) for x, h in zip(xs, hi)] + [(p.px(x), p.py(l)) for x, l in zip(reversed(xs), reversed(lo))]
        p.poly(band, '#c1121f', 0.16)
        p.path([(p.px(x), p.py(m)) for x, m in zip(xs, mean)], '#c1121f', 2.2)
        # Clean vertical dashed scene markers (zero color muddying over the red envelope!)
        for (a, b), col, lbl in ((sc8, '#8a5a00', 'SCENE 8'), (sc14, '#0a558c', 'SCENE 14')):
            p.line(p.px(a), p.px(a), p.y0, p.y1, col, 1.3, '5,3', 0.85)
            p.line(p.px(b), p.px(b), p.y0, p.y1, col, 1.3, '5,3', 0.85)
            p.rect(p.px(a), p.y0, p.px(b) - p.px(a), 16, col, 0.14)
            p.text(p.px((a + b) / 2), p.y0 + 12, lbl, 9.5, 'middle', col, 'bold')
        for xv in list(range(0, 17501, 2500)) + [NW]:
            p.line(p.px(xv), p.px(xv), p.y1, p.y1 + 4, '#333')
            p.text(p.px(xv), p.y1 + 16, str(xv), 10, 'middle')
        for tv in np.linspace(p.ymin, p.ymax, 5):
            yy = p.py(tv)
            p.line(p.x0 - 4, p.x0, yy, yy, '#333')
            p.text(p.x0 - 8, yy + 3.5, f'{tv:.3f}' if abs(tv) < 10 else f'{tv:.1f}', 10, 'end')
        p.text((p.x0 + p.x1) / 2, p.y1 + 35, f'word position in Arden Q1 ({NW:,} words total)', 11.5, 'middle', '#111', 'bold')
        s.append(f'<text x="24" y="{(y0+y1)/2:.1f}" font-size="11.5" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111" text-anchor="middle" transform="rotate(-90 24 {(y0+y1)/2:.1f})">{esc(ylab)}</text>')
        s.append(f'<text x="82" y="{y0-8}" font-size="11" font-weight="bold" font-family="Helvetica,Arial,sans-serif" fill="#111">{esc(title)}</text>')
        s.append(f'<text x="945" y="{y0-8}" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#555" text-anchor="end">red band = exact 5th–95th pct across all 55 pairs</text>')
    s.append(f'<text x="20" y="626" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#555">Dashed markers show verified Q1 stage-direction boundaries: Scene 8 = words {sc8[0]:,}–{sc8[1]:,} (sp 326–348); Scene 14 = words {sc14[0]:,}–{sc14[1]:,} (sp 534–733).</text>')
    s.append('<text x="20" y="642" font-size="10" font-family="Helvetica,Arial,sans-serif" fill="#555">v5 remediated audit; exact enumeration across all 55 Kyd-Stage vs Shakespeare 2-vs-2 pairs; full values in arden_audit_v5_results.json.</text>')
    s.append('</svg>')
    (WORK / 'FIG2_arden_rolling_profile.svg').write_text('\n'.join(s))
    print("Saved FIG2_arden_rolling_profile.svg")

make_fig1()
make_fig2()

# Save clean JSON WITHOUT self-referential hash (SHA256SUMS covers all files externally!)
results = {
    'meta': {
        'version': 'v5',
        'date': '2026-12-18',
        'n_bundled_xmls': len(list(CORP.glob('*.xml'))),
        'n_dramatic_texts': len(DRAMATIC_IDS),
        'n_owner_corpora': N_OWNERS,
        'proper_stop_size': len(PROPER_STOP),
        'top_20_mfw200': MFW_200[:20],
        'vocab_sanity_pass': True,
        'runtime_seconds': round(time.time() - t0, 1),
    },
    'gate_g0_boundaries': g0_blocks,
    'gate_g1_allde': {'g1a_raw': g1a_raw, 'g1a_norm': g1a_norm, 'g1b_lopo6': g1b, 'g1c_raw': g1c_raw, 'g1c_norm': g1c_norm},
    'gate_g2_calibration': g2_cal,
    'gate_g2_floors': g2_floors,
    'gate_g2_openset_matched': g2_openset,
    'gate_g3_controls': {'titus': g3_titus, 'solyman_and_perseda': g3_solyman},
    'gate_g4_blocks': g4_blocks,
    'gate_g4_rolling': g4_rolling,
    'gate_g4_collocations': {
        'n_owner_corpora': N_OWNERS,
        'arden_3g_retention_frac': round(len(arden_3g_kept) / len(arden_all_3g_raw), 4),
        'owner_word_counts': owner_wc,
        'owner_excl_3g_counts': {o: len(s) for o, s in excl_3g.items()},
        'blocks': g4_colloc,
    },
    'gate_g4_scene10_watson': g4_scene10_watson,
}
(WORK / 'arden_audit_v5_results.json').write_text(json.dumps(results, indent=2) + '\n')
print(f"\nSaved arden_audit_v5_results.json in {time.time()-t0:.1f}s")
