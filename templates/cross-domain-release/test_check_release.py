#!/usr/bin/env python3
"""Unit tests for check_release.py."""
from __future__ import annotations

import hashlib
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_release import check_package

GOOD_PREREG = """# PREREG.md

## Positive control
Recover a known benchmark case before scanning.

## Null control
Run 400 shuffled decoy controls.

## What this cannot prove
This test cannot establish causation or date physical features.
"""


def write_sha256sums(pkg: Path) -> None:
    lines = []
    for p in sorted(pkg.rglob("*")):
        if not p.is_file() or p.name == "SHA256SUMS":
            continue
        rel = p.relative_to(pkg).as_posix()
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        lines.append(f"{digest}  {rel}")
    (pkg / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_valid_pkg(base: Path) -> Path:
    pkg = base / "demo_release"
    pkg.mkdir()
    (pkg / "README.md").write_text("# Demo release\n\nReproducible example.\n", encoding="utf-8")
    (pkg / "PREREG.md").write_text(GOOD_PREREG, encoding="utf-8")
    (pkg / "results.json").write_text('{"status": "clean_negative", "nulls": 400}\n', encoding="utf-8")
    (pkg / "table.csv").write_text("id,score\n1,0.5\n2,0.1\n", encoding="utf-8")
    (pkg / "run_checks.sh").write_text("#!/usr/bin/env bash\nset -e\ntest -f results.json\necho PASS\n", encoding="utf-8")
    write_sha256sums(pkg)
    return pkg


class CheckReleaseTests(unittest.TestCase):
    def test_valid_package_passes_clean_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            self.assertEqual(check_package(pkg, clean_copy=True), [])

    def test_tampered_file_fails_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            (pkg / "results.json").write_text('{"status": "altered"}\n', encoding="utf-8")
            errs = check_package(pkg)
            self.assertTrue(any("hash mismatch" in e for e in errs))

    def test_unlisted_file_fails_sha(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            (pkg / "extra.txt").write_text("surprise\n", encoding="utf-8")
            errs = check_package(pkg)
            self.assertTrue(any("unlisted file" in e for e in errs))

    def test_leaked_path_and_email_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            (pkg / "README.md").write_text(
                "# Demo\nPath " + "/Us" + "ers/alice/work and email " + "alice" + "@example.com\n",
                encoding="utf-8",
            )
            write_sha256sums(pkg)
            errs = check_package(pkg)
            self.assertTrue(any("abs_macos_path" in e for e in errs))
            self.assertTrue(any("email" in e for e in errs))

    def test_missing_epistemic_boundary_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            (pkg / "PREREG.md").write_text("# PREREG\nPositive control and null control.\n", encoding="utf-8")
            write_sha256sums(pkg)
            errs = check_package(pkg)
            self.assertTrue(any("epistemic boundary" in e for e in errs))

    def test_bad_csv_and_unclosed_fence_caught(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            (pkg / "table.csv").write_text("a,b\n1\n", encoding="utf-8")
            (pkg / "README.md").write_text("# Demo\n```python\nprint(1)\n", encoding="utf-8")
            write_sha256sums(pkg)
            errs = check_package(pkg)
            self.assertTrue(any("CSV column widths" in e for e in errs))
            self.assertTrue(any("unclosed fenced code block" in e for e in errs))

    def test_cli_exit_code_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pkg = build_valid_pkg(Path(tmp))
            proc = subprocess.run(
                ["python3", str(Path(__file__).with_name("check_release.py")), str(pkg), "--clean-copy"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("CHECK_RELEASE: PASS", proc.stdout)


if __name__ == "__main__":
    unittest.main()
