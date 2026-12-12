# 0001 - Package layout and tooling

- Status: accepted (Milestone 0 adopts the tooling; Milestone 1 does the layout move)
- Date: 2026-12-11

## Context

The project began as one `analyzer.py` script with no tests. It is going to
become an installable CLI that other repositories run in CI, so it needs a
layout that packages cleanly, and tooling that catches regressions. The first
test run found that the nesting check had never worked, which shows what the
missing tests were costing.

## Decision

1. **Layout:** the `src/` layout (`src/ai_code_reviewer/`) with a single
   `pyproject.toml` (PEP 621 `[project]` table), moved in Milestone 1. Until
   then `analyzer.py` stays at the root and pytest finds it via
   `pythonpath = ["."]`.
2. **Tests:** pytest + pytest-cov with branch coverage, gated at 90%.
3. **Lint/format:** ruff (replaces flake8 + isort + black in one tool).
4. **Types:** mypy in `--strict` mode from day one, while the codebase is small
   and it's cheap to do.
5. **CI:** GitHub Actions, matrix on the oldest (3.10) and newest (3.13)
   supported Python. 3.10 is the floor because `match` statements (`ast.Match`)
   are part of the nesting check.
6. **Dev dependencies** are pinned in `requirements-dev.txt` so CI is
   reproducible; Milestone 1 can move them to a `[project.optional-dependencies]`
   `dev` extra.

## Alternatives considered

- **Flat layout** (`ai_code_reviewer/` at the root): simpler, but tests can
  import the working copy instead of the installed package, which hides
  packaging bugs. `src/` is what the Python Packaging Authority recommends.
- **setup.py / setup.cfg:** legacy; `pyproject.toml` is the standard.
- **Poetry / Hatch / uv project management:** all fine, but plain
  `pyproject.toml` + pip is the most widely understood and has no extra tool to
  install. The build backend can be chosen in Milestone 1 (setuptools is the
  conservative choice).
- **flake8 + black + isort:** three tools and three configs for what ruff does
  in one, and ruff is much faster.
- **unittest:** in the standard library, but pytest's fixtures (`tmp_path`,
  `capsys`, `monkeypatch`) and plain `assert` make the tests shorter.

## Consequences

- Every change gets checked by tests, lint and type checks before merge.
- The Milestone 1 move changes import paths; the tests move with the code.
- Coverage gate may need adjusting if CLI glue grows; it should stay >= 90%.
