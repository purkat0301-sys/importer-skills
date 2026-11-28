# Changelog

## 0.1.0 - 2026-11-29

### Added
- Skills: `landed-cost`, `reorder-point`, `invoice-check`, `month-end-checklist`.
- Standard-library scripts with 13 tests, including cross-checks against the landed-cost and reorder-point CLIs.
- Test that fails on any hard-coded tax or duty rate; agent-skill-lint `--strict` in CI.
