#!/usr/bin/env python3
"""Stream CLIWOC21.ods ONCE into a compact gzipped TSV of navigation columns."""
import csv, gzip, sys, time, zipfile
from pathlib import Path
from lxml import etree

ODS = Path(__file__).resolve().parent / "CLIWOC21.ods"
OUT = Path(__file__).resolve().parent / "cliwoc_nav.tsv.gz"

KEEP = [
    "YR", "MO", "DY", "HR", "latitude", "longitude", "C1",
    "ShipName", "Nationality", "Company", "VoyageFrom", "VoyageTo", "VoyageIni", "DASnumber",
    "Year", "Month", "Day", "Calendar", "Anchored", "PosCoastal",
    "drLatDeg", "drLatMin", "drLatSec", "drLatHem",
    "drLongDeg", "drLongMin", "drLongSec", "drLongHem",
    "LatDeg", "LatMin", "LatSec", "LatHem",
    "LongDeg", "LongMin", "LongSec", "LongHem",
    "LatInd", "LonInd", "ZeroMeridian",
    "LMname1", "LMdistance1", "CMG", "Distance", "Decl", "RefenceCourse", "ReferenceWindDirection",
    "CurrentDir", "CurrentSpeed", "EstError", "ApplError",
    "NameArchiveSet", "LogbookIdent", "ImageNumber", "AllWindDirections", "AllWindForces", "D", "W",
]

NS = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TNS = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
ONS = "{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"

def parse_row_sparse(elem, max_col):
    """Return list of (col_idx, text) for non-empty cells up to max_col."""
    out = {}
    col = 0
    for c in elem:
        if c.tag != f"{NS}table-cell":
            continue
        rep = int(c.get(f"{NS}number-columns-repeated", "1"))
        if col > max_col:
            break
        # fast text extraction
        p_els = c.findall(f"{TNS}p")
        if p_els:
            txt = "".join(pe.text or "" for pe in p_els)
        else:
            txt = c.get(f"{ONS}value", "")
        if txt:
            txt = txt.replace("\t", " ").replace("\n", " ").replace("\r", " ").strip()
            end = min(col + rep, max_col + 1)
            for k in range(col, end):
                out[k] = txt
        col += rep
    return out

def main():
    t0 = time.time()
    n_rows = 0
    n_nonempty = 0
    with zipfile.ZipFile(ODS) as z, z.open("content.xml") as f, gzip.open(OUT, "wt", encoding="utf-8", newline="") as gf:
        w = csv.writer(gf, delimiter="\t", lineterminator="\n")
        idx_map = None
        max_col = 180
        for _, elem in etree.iterparse(f, events=("end",), tag=f"{NS}table-row"):
            rep_r = int(elem.get(f"{NS}number-rows-repeated", "1"))
            if idx_map is None:
                raw = parse_row_sparse(elem, 200)
                name_to_i = {v: k for k, v in raw.items()}
                missing = [k for k in KEEP if k not in name_to_i]
                if missing:
                    print("MISSING_COLS:", missing, flush=True)
                keep_cols = [k for k in KEEP if k in name_to_i]
                idx_map = [name_to_i[k] for k in keep_cols]
                max_col = max(idx_map)
                w.writerow(keep_cols)
                elem.clear()
                print(f"HEADER cols={len(keep_cols)} max_col={max_col}", flush=True)
                continue
            if rep_r > 100:
                # Trailing empty repeated rows in ODS
                elem.clear()
                continue
            raw = parse_row_sparse(elem, max_col)
            if not raw:
                elem.clear()
                continue
            vals = [raw.get(i, "") for i in idx_map]
            # skip completely blank rows across kept columns
            if any(vals):
                for _ in range(rep_r):
                    w.writerow(vals)
                    n_rows += 1
                    if raw.get(idx_map[4]) or raw.get(idx_map[5]):
                        n_nonempty += 1
            elem.clear()
            if n_rows and n_rows % 50000 == 0:
                print(f"  parsed {n_rows:,} rows ({time.time()-t0:.1f}s)", flush=True)
    sz = OUT.stat().st_size
    print(f"DONE rows={n_rows:,} with_latlon={n_nonempty:,} out_bytes={sz:,} ({sz/1e6:.2f} MB) elapsed={time.time()-t0:.1f}s", flush=True)

if __name__ == "__main__":
    main()
