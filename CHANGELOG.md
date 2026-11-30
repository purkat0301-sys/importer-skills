# Changelog

## Unreleased

## 0.2.0 - 2026-11-30

### Added
- Skill `supplier-quote-compare`: ranks supplier quotes for the quantity you need. Orders are raised to the MOQ and rounded up to whole packs, the best price break the order reaches is used, and landed cost per unit, total outlay, cost per needed unit, extra units and the cash tied up in them are reported. Late (`--need-by-days`) and expired (`--today` vs `valid_until`) quotes are flagged and ranked last. Standard-library script `compare_quotes.py`, column and formula reference, `examples/quotes.csv`.
- Tests: hand-calculated ranking, price-break, pack-rounding and input-error cases; the new skill is included in the frontmatter, disclaimer and no-hard-coded-rate tests.

### Changed
- CI: GitHub Actions are pinned to commit SHAs, git installs in CI and git dependencies are pinned to commit SHAs, and third-party Python packages are installed with `constraints-ci.txt` (exact versions, regenerated with `uv pip compile`). No code change.

## 0.1.0 - 2026-11-29

### Added
- Skills: `landed-cost`, `reorder-point`, `invoice-check`, `month-end-checklist`.
- Standard-library scripts with 13 tests, including cross-checks against the landed-cost and reorder-point CLIs.
- Test that fails on any hard-coded tax or duty rate; agent-skill-lint `--strict` in CI.
