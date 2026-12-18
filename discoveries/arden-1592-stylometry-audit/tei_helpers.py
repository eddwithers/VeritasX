#!/usr/bin/env python3
"""Pure helper module for EEBO-TCP TEI-XML parsing and Early Modern orthographic normalisation (v5).

Fixes from v4 Carbon audit:
  1. Inline TEI tags (<hi>, <g>, <seg>, etc.) concatenate without injecting spaces (fixes inline word splits).
  2. Unicode NFKD diacritic stripping + Early Modern nasal macron expansion (e.g. 'thee' from 'thée',
     'from' from 'frō', 'them' from 'thē', 'v' from 'ʋ').
  3. Removed duplicate ambiguous 'weare' key from NORM_MAP (previously overwrote 'were' with 'wear').
  4. Poem extractor (extract_poem_words) strips <note> elements and skips Latin divs (lang='lat').
"""
from __future__ import annotations
import re
import unicodedata

def strip_ns(t: str) -> str:
    return t.split('}', 1)[-1] if '}' in t else t

# Nasal macron expansions (Early Modern printer abbreviation stroke U+0304 over vowel)
MACRON_WORDS = {
    'fro\u0304': 'from', 'the\u0304': 'them', 'me\u0304': 'men', 'whe\u0304': 'when',
    'tha\u0304': 'than', 'i\u0304': 'in', 'o\u0304': 'on', 'a\u0304': 'an',
    'hi\u0304': 'him', 'co\u0304': 'com', 'ca\u0304': 'can', 'ma\u0304': 'man',
    'be\u0304': 'ben', 'dow\u0304': 'down', 'raynu\u0304': 'raynum', 'kaynu\u0304': 'kaynum',
    'u\u0304': 'um', 'e\u0304': 'em', 'a\u0304': 'an',
}

NORM_MAP = {
    'hee': 'he', 'shee': 'she', 'mee': 'me', 'wee': 'we', 'bee': 'be', 'yee': 'ye',
    'doe': 'do', 'dooe': 'do', 'goe': 'go', 'soe': 'so', 'noe': 'no', 'too': 'too',
    'vpon': 'upon', 'vppon': 'upon', 'vnto': 'unto', 'vnder': 'under', 'vp': 'up', 'vs': 'us',
    'haue': 'have', 'hath': 'hath', 'doth': 'doth', 'dooth': 'doth', 'doeth': 'doth',
    'loue': 'love', 'giue': 'give', 'liue': 'live', 'aboue': 'above', 'moue': 'move', 'proue': 'prove',
    'euer': 'ever', 'neuer': 'never', 'euery': 'every', 'ouer': 'over', 'euen': 'even', 'heauen': 'heaven',
    'selfe': 'self', 'himselfe': 'himself', 'herselfe': 'herself', 'myselfe': 'myself', 'thyselfe': 'thyself',
    'shal': 'shall', 'shalt': 'shalt', 'wil': 'will', 'wilt': 'wilt', 'wel': 'well', 'al': 'all',
    'bin': 'been', 'bene': 'been', 'beene': 'been', 'againe': 'again', 'against': 'against',
    'onely': 'only', 'onelie': 'only', 'truly': 'truly', 'truely': 'truly', 'surely': 'surely',
    'vvhich': 'which', 'whiche': 'which', 'vvhose': 'whose', 'vvho': 'who', 'vvhat': 'what',
    'vvhen': 'when', 'vvhere': 'where', 'vvhy': 'why', 'vvith': 'with', 'vvill': 'will',
    'vvould': 'would', 'vvere': 'were', 'vvas': 'was', 'vve': 'we', 'vvee': 'we',
    'vveare': 'were', 'frome': 'from', 'sonne': 'son', 'sunne': 'sun',
    'theyr': 'their', 'theire': 'their', 'theym': 'them', 'thie': 'thy', 'myne': 'mine', 'thyne': 'thine',
    'owne': 'own', 'nowe': 'now', 'howe': 'how', 'knowe': 'know', 'showe': 'show', 'shew': 'show',
    'shewe': 'show', 'here': 'here', 'heere': 'here', 'heare': 'hear', 'theare': 'there',
    'com': 'come', 'comming': 'coming', 'some': 'some', 'som': 'some', 'done': 'done', 'don': 'done',
    'yff': 'if', 'yf': 'if', 'yn': 'in', 'ys': 'is', 'yt': 'it', 'hys': 'his', 'thys': 'this',
    'hym': 'him', 'bie': 'by', 'whie': 'why', 'nott': 'not', 'butt': 'but', 'forr': 'for',
    'ande': 'and', 'thatt': 'that', 'wyth': 'with', 'fro': 'from', 'intoo': 'into', 'oute': 'out',
    'aboute': 'about', 'coulde': 'could', 'shoulde': 'should', 'woulde': 'would', 'mighte': 'might',
    'muste': 'must', 'maye': 'may', 'canne': 'can', 'canot': 'cannot', 'didde': 'did', 'hadde': 'had',
    'wase': 'was', 'arte': 'art', 'amme': 'am', 'yett': 'yet', 'moste': 'most',
    'muche': 'much', 'suche': 'such', 'eache': 'each', 'bothe': 'both', 'anie': 'any', 'manie': 'many',
    'nothinge': 'nothing', 'att': 'at', 'til': 'till', 'vntill': 'until', 'indeede': 'indeed',
    'naye': 'nay', 'aye': 'ay', 'oh': 'o', 'alasse': 'alas', 'loe': 'lo', 'goode': 'good',
    'greate': 'great', 'faire': 'fair', 'sweete': 'sweet', 'deare': 'dear', 'poore': 'poor',
    'harte': 'heart', 'hart': 'heart', 'soule': 'soul', 'deathe': 'death', 'lyfe': 'life',
    'bloud': 'blood', 'hande': 'hand', 'eies': 'eyes', 'eie': 'eye', 'kinge': 'king', 'lorde': 'lord',
    'manne': 'man', 'menne': 'men', 'godde': 'god', 'daye': 'day', 'nighte': 'night', 'tyme': 'time',
    'worlde': 'world', 'speake': 'speak', 'saye': 'say', 'telle': 'tell', 'looke': 'look',
    'thinke': 'think', 'feare': 'fear', 'beare': 'bear', 'sweare': 'swear',
    'leaue': 'leave', 'deade': 'dead', 'heade': 'head', 'frend': 'friend', 'freind': 'friend',
    'wyfe': 'wife', 'howse': 'house', 'hoame': 'home', 'awaye': 'away', 'downe': 'down',
    'agayne': 'again', 'hether': 'hither', 'thether': 'thither', 'befor': 'before',
    'betweene': 'between', 'thorow': 'through', 'thorough': 'through',
    'cheere': 'cheer', 'seene': 'seen', 'keepe': 'keep', 'greene': 'green',
}

def clean_surface_text(text: str) -> str:
    """Clean Early Modern Unicode characters before tokenising (preserves word integrity)."""
    text = text.replace('ſ', 's').replace('Ʋ', 'V').replace('ʋ', 'v')
    # Decompose accented letters (e.g. é -> e + U+0301) while keeping macron U+0304 briefly for expansion
    text = unicodedata.normalize('NFKD', text)
    # Strip combining marks EXCEPT U+0304 (macron)
    text = ''.join(ch for ch in text if unicodedata.category(ch) != 'Mn' or ch == '\u0304')
    return text

def expand_macron_token(raw_w: str) -> str:
    low = raw_w.lower()
    if '\u0304' not in low:
        return low
    if low in MACRON_WORDS:
        return MACRON_WORDS[low]
    # Generic fallback: vowel + macron at word end -> vowel + 'm' (or strip macron if internal)
    if low.endswith('o\u0304'):
        return low[:-1] + 'm'
    if low.endswith('e\u0304'):
        return low[:-1] + 'n'
    return low.replace('\u0304', '')

def norm_token(w: str) -> str:
    w = expand_macron_token(clean_surface_text(w))
    w = w.replace('vv', 'w').strip("'")
    if not w:
        return ''
    if w in NORM_MAP:
        return NORM_MAP[w]
    if w.startswith('v') and len(w) > 1 and w[1] in 'aeiouy':
        cand = 'u' + w[1:]
        if cand in NORM_MAP:
            return NORM_MAP[cand]
    if len(w) > 3 and w.endswith('ie'):
        w = w[:-2] + 'y'
    return NORM_MAP.get(w, w)

SKIP_TAGS = {'speaker', 'stage', 'note', 'fw', 'pb', 'head'}
BLOCK_TAGS = {'l', 'p', 'ab', 'lg', 'div', 'sp'}

def collect_clean_text(el) -> str:
    """Collect TEI text without splitting words across inline tags (<hi>, <g>, <seg>, etc.)."""
    out: list[str] = []
    if el.text:
        out.append(el.text)
    for ch in el:
        tag = strip_ns(ch.tag)
        if tag not in SKIP_TAGS:
            inner = collect_clean_text(ch)
            if tag in BLOCK_TAGS:
                out.append(' ' + inner + ' ')
            else:
                out.append(inner)
        if ch.tail:
            out.append(ch.tail)
    return ''.join(out)

TOKEN_RE = re.compile(r"[A-Za-z'\u0304]+")

def tokenise_clean(text: str) -> tuple[list[str], list[str]]:
    cleaned = clean_surface_text(text)
    raw_toks = []
    norm_toks = []
    for m in TOKEN_RE.findall(cleaned):
        raw_w = expand_macron_token(m).strip("'")
        if not raw_w:
            continue
        raw_toks.append(raw_w)
        nw = norm_token(raw_w)
        if nw:
            norm_toks.append(nw)
    return raw_toks, norm_toks

def extract_play_speeches(node) -> list[dict]:
    speeches = []
    for sp in node.iter():
        if strip_ns(sp.tag) != 'sp':
            continue
        spk = ''
        for ch in sp:
            if strip_ns(ch.tag) == 'speaker':
                spk = re.sub(r'\s+', ' ', ''.join(ch.itertext())).strip()
                break
        lines = []
        for l_el in sp.iter():
            if strip_ns(l_el.tag) == 'l':
                lt = re.sub(r'\s+', ' ', collect_clean_text(l_el)).strip()
                if lt:
                    lines.append(lt)
        full = re.sub(r'\s+', ' ', collect_clean_text(sp)).strip()
        raw_toks, norm_toks = tokenise_clean(full)
        speeches.append({
            'speaker': spk,
            'raw': raw_toks,
            'norm': norm_toks,
            'lines': lines,
            'text': full,
        })
    return speeches

def extract_poem_words(root) -> list[str]:
    """Extract English verse tokens from TEI lyric texts, skipping <note> and Latin divs."""
    body = next(el for el in root.iter() if strip_ns(el.tag) == 'body')
    toks: list[str] = []

    def is_latin(el) -> bool:
        for k, v in el.attrib.items():
            if 'lang' in k.lower() and v.lower().startswith('lat'):
                return True
        return False

    def walk(el):
        tag = strip_ns(el.tag)
        if tag in SKIP_TAGS or is_latin(el):
            return
        if tag == 'l':
            _, norm_toks = tokenise_clean(collect_clean_text(el))
            toks.extend(norm_toks)
            return
        for ch in el:
            walk(ch)

    walk(body)
    return toks
