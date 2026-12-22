#!/usr/bin/env python3
"""Standalone stdlib-only release gate checker for VeritasX cross-domain investigations.

Verifies:
  1. Required package docs (README.md, PREREG.md, SHA256SUMS) and core PREREG sections.
  2. SHA256SUMS integrity and completeness (detects missing, altered, and unlisted files).
  3. JSON validity and uniform CSV column counts.
  4. Markdown hygiene (balanced code fences, balanced inline backticks, no duplicate headings).
  5. Accidental leak scan (home paths, mDNS hostnames, API/GitHub tokens, raw emails).
  6. Optional --clean-copy execution of run_checks.sh inside an isolated temp directory.

Usage:
  python3 check_release.py <release_dir> [--clean-copy] [--skip-sha]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKIP_BINARY_SUFFIXES = {
    ".gz", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".pdf", ".bin", ".fits", ".tif", ".tiff", ".sqlite", ".db",
}
IGNORED_NAMES = {".DS_Store"}
IGNORED_DIRS = {"__pycache__", ".git"}

LEAK_PATTERNS = [
    (re.compile(r"/Us" + r"ers/[A-Za-z0-9._-]+"), "abs_macos_path"),
    (re.compile(r"/ho" + r"me/[A-Za-z0-9._-]+"), "abs_linux_path"),
    (re.compile(r"[A-Za-z]:\\Users\\[A-Za-z0-9._-]+"), "abs_windows_path"),
    (re.compile(r"(?<![A-Za-z0-9])~" + r"/"), "tilde_path"),
    (re.compile(r"\b[A-Za-z0-9-]+\.lo" + r"cal\b"), "local_hostname"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}"), "api_key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}"), "gh_token"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "email"),
]

REQUIRED_PREREG_MARKERS = [
    ("positive control", re.compile(r"positive\s+control|known[- ]positive|known\s+co[- ]authored|blind\s+control", re.I)),
    ("null or decoy control", re.compile(r"\bnull\b|decoy|randomis|randomiz|open[- ]set", re.I)),
    ("epistemic boundary", re.compile(r"cannot\s+prove|epistemic\s+boundary|what\s+this\s+(?:cannot|does\s+not)", re.I)),
]


def iter_release_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.name in IGNORED_NAMES:
            continue
        rel_parts = set(p.relative_to(root).parts[:-1])
        if rel_parts & IGNORED_DIRS:
            continue
        if p.is_symlink():
            files.append(p)
            continue
        files.append(p)
    return files


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sha256sums(root: Path, files: list[Path]) -> list[str]:
    errs: list[str] = []
    manifest = root / "SHA256SUMS"
    if not manifest.is_file():
        return ["Missing required file: SHA256SUMS"]

    expected: dict[str, str] = {}
    for lineno, line in enumerate(manifest.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+)$", line)
        if not m:
            errs.append(f"SHA256SUMS:{lineno}: malformed checksum line")
            continue
        digest, rel = m.group(1).lower(), m.group(2).strip()
        if rel.startswith("./"):
            rel = rel[2:]
        if rel in expected:
            errs.append(f"SHA256SUMS:{lineno}: duplicate entry {rel!r}")
        expected[rel] = digest

    actual_rels = {
        p.relative_to(root).as_posix()
        for p in files
        if p.relative_to(root).as_posix() != "SHA256SUMS"
    }

    for rel in sorted(actual_rels - set(expected)):
        errs.append(f"SHA256SUMS: unlisted file in release directory: {rel}")
    for rel, digest in sorted(expected.items()):
        target = root / rel
        if not target.is_file():
            errs.append(f"SHA256SUMS: listed file missing: {rel}")
            continue
        if target.is_symlink():
            errs.append(f"SHA256SUMS: symlink not allowed in release: {rel}")
            continue
        got = sha256_file(target)
        if got != digest:
            errs.append(f"SHA256SUMS: hash mismatch for {rel} (expected {digest[:12]}, got {got[:12]})")
    return errs


def check_markdown(rel: str, text: str) -> list[str]:
    errs: list[str] = []
    in_fence = False
    prev_heading: str | None = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.count("`") % 2 != 0:
            errs.append(f"{rel}:{lineno}: unmatched inline backtick")
        if line.startswith("#"):
            cur = line.strip()
            if cur == prev_heading:
                errs.append(f"{rel}:{lineno}: consecutive duplicate heading {cur!r}")
            prev_heading = cur
    if in_fence:
        errs.append(f"{rel}: unclosed fenced code block")
    return errs


def check_package(root: Path, *, skip_sha: bool = False, clean_copy: bool = False) -> list[str]:
    errs: list[str] = []
    if not root.is_dir():
        return [f"Not a directory: {root}"]

    files = iter_release_files(root)
    rel_set = {p.relative_to(root).as_posix() for p in files}

    for req in ("README.md", "PREREG.md"):
        if req not in rel_set:
            errs.append(f"Missing required file: {req}")

    if "PREREG.md" in rel_set:
        prereg_txt = (root / "PREREG.md").read_text(encoding="utf-8", errors="replace")
        for label, pat in REQUIRED_PREREG_MARKERS:
            if not pat.search(prereg_txt):
                errs.append(f"PREREG.md: missing required section/mention for {label}")

    if not skip_sha:
        errs.extend(check_sha256sums(root, files))

    for p in files:
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            errs.append(f"{rel}: symlink not allowed in release package")
            continue
        if p.suffix.lower() in SKIP_BINARY_SUFFIXES:
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")

        if p.suffix.lower() == ".json":
            try:
                json.loads(txt)
            except json.JSONDecodeError as exc:
                errs.append(f"{rel}: invalid JSON ({exc})")

        if p.suffix.lower() == ".csv":
            rows = list(csv.reader(txt.splitlines()))
            if not rows:
                errs.append(f"{rel}: empty CSV")
            else:
                widths = {len(r) for r in rows}
                if len(widths) != 1:
                    errs.append(f"{rel}: inconsistent CSV column widths {sorted(widths)}")

        if p.suffix.lower() == ".md":
            errs.extend(check_markdown(rel, txt))

        for pat, label in LEAK_PATTERNS:
            for m in pat.finditer(txt):
                errs.append(f"{rel}: potential {label} ({m.group(0)!r})")

    if clean_copy:
        runner = root / "run_checks.sh"
        if not runner.is_file():
            errs.append("--clean-copy requested, but run_checks.sh is missing")
        else:
            with tempfile.TemporaryDirectory(prefix="veritasx_clean_") as tmp:
                dest = Path(tmp) / root.name
                shutil.copytree(root, dest, symlinks=True)
                proc = subprocess.run(
                    ["bash", "run_checks.sh"],
                    cwd=dest,
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if proc.returncode != 0:
                    tail = (proc.stderr or proc.stdout).strip().splitlines()[-3:]
                    errs.append(f"clean-copy run_checks.sh failed (exit {proc.returncode}): {' | '.join(tail)}")
    return errs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify a VeritasX cross-domain release package.")
    parser.add_argument("release_dir", type=Path, help="Path to release directory")
    parser.add_argument("--clean-copy", action="store_true", help="Run run_checks.sh in an isolated temp copy")
    parser.add_argument("--skip-sha", action="store_true", help="Skip SHA256SUMS verification (draft checks)")
    args = parser.parse_args(argv)

    errs = check_package(args.release_dir.resolve(), skip_sha=args.skip_sha, clean_copy=args.clean_copy)
    if errs:
        print(f"CHECK_RELEASE: FAIL ({len(errs)} issues)")
        for e in errs:
            print(f"  - {e}")
        return 1
    print("CHECK_RELEASE: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
