# Changelog

## Unreleased

### Changed
- CI: GitHub Actions are pinned to commit SHAs, git installs in CI and git dependencies are pinned to commit SHAs, and third-party Python packages are installed with `constraints-ci.txt` (exact versions, regenerated with `uv pip compile`). No code change.

## 0.1.0 - 2026-11-29

### Added
- Skills: `landed-cost`, `reorder-point`, `invoice-check`, `month-end-checklist`.
- Standard-library scripts with 13 tests, including cross-checks against the landed-cost and reorder-point CLIs.
- Test that fails on any hard-coded tax or duty rate; agent-skill-lint `--strict` in CI.
