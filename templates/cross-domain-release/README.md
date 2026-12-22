# Cross-Domain Release Starter Kit

A zero-dependency starter kit for running reproducible, control-checked, open-data investigations across **any** domain — astronomy, museum provenance, historical archives, literary stylometry, ecology, geospatial screening, or combinatorics.

## Contents

- `PREREG_TEMPLATE.md` — freeze your hypothesis, positive control, 400+ null/open-set decoys, and `"What this cannot prove"` boundary before measuring.
- `check_release.py` — standalone Python 3.10+ stdlib gate checker (no pip installs required). Checks:
  1. Required files (`README.md`, `PREREG.md`, `SHA256SUMS`) and required `PREREG.md` guard sections (positive control, null/decoy control, epistemic boundary).
  2. `SHA256SUMS` completeness and cryptographic integrity (flags missing, altered, and unlisted files).
  3. JSON parse validity and uniform CSV column widths.
  4. Markdown hygiene (balanced code fences, balanced inline backticks, no consecutive duplicate headings).
  5. Accidental leak scan (local home-directory paths, mDNS local hostnames, API keys, GitHub tokens, and raw email addresses).
  6. Optional `--clean-copy`: copies the package into a fresh temporary directory and runs `run_checks.sh` to verify clean offline reproduction.
- `test_check_release.py` — self-tests verifying `check_release.py` passes clean packages and rejects tampered/leaky ones.

## Five-Minute Quickstart

```bash
mkdir my-investigation && cd my-investigation
cp /path/to/VeritasX/templates/cross-domain-release/PREREG_TEMPLATE.md PREREG.md
# 1. Edit PREREG.md BEFORE running target measurements.
# 2. Run your analysis + positive/null controls; add README.md and run_checks.sh (optional).
# 3. Generate SHA256SUMS last:
find . -type f ! -name SHA256SUMS | sed 's|^\./||' | LC_ALL=C sort | xargs shasum -a 256 > SHA256SUMS
# 4. Gate-check the release directory:
python3 /path/to/VeritasX/templates/cross-domain-release/check_release.py . --clean-copy
```

Run the checker's own unit tests any time:

```bash
python3 test_check_release.py
```

Read [`../../METHOD.md`](../../METHOD.md) for the full five-stage verification contract and worked real-world examples.
