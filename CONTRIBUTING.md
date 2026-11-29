# Contributing

1. One folder per skill under `skills/`, folder name = `name` in the frontmatter.
2. Include the "not tax advice" disclaimer and no hard-coded tax or duty rates.
3. Add tests for any script in `tests/`.
4. `pytest` and `agent-skill-lint skills --strict` must pass.

## Dependency pins

CI installs third-party packages with `constraints-ci.txt` and uses GitHub Actions pinned to commit SHAs. To refresh the pins, run `echo pytest > requirements.in && uv pip compile requirements.in --universal --python-version 3.10 -o constraints-ci.txt`, run the tests, and open a pull request.
