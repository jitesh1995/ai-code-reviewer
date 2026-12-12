# Roadmap

Goal: turn `ai-code-reviewer` from a single script into a real, installable
Python CLI that reviews code with AST checks and can run in CI on other
repositories. Milestones run in order; each task lands with tests and a
`docs/LEARNING.md` entry.

## Milestone 0 - Trustworthy baseline (done)

- [x] Fix the nesting-depth check, which never fired: you can't refactor a check you can't trust
- [x] Fix length measurement (`end_lineno`) and check `async def` functions so the results are correct
- [x] Count `elif` chains as one level, so the check doesn't flag good code
- [x] pytest suite with branch coverage >= 90%, so later refactors are safe
- [x] ruff + mypy `--strict` config, so style and type errors are caught early
- [x] GitHub Actions CI (Python 3.10 + 3.13), so every PR is checked
- [x] Exit codes 0/1/2, so a CI job can fail on findings
- [x] ADR 0001: package layout and tooling choices

## Milestone 1 - Installable package

- [ ] Move to `src/ai_code_reviewer/` layout with `pyproject.toml` `[project]` metadata (ADR 0001): `pip install .` is how users get it
- [ ] Split into `checks/` (one module per rule) + `engine.py` + `cli.py`: each rule is small and tested on its own
- [ ] `Finding` dataclass (rule id, severity, file, line, column, message) instead of strings: needed for JSON/SARIF
- [ ] `argparse` CLI: multiple files/directories, recursive discovery, `--exclude`: real repos have more than one file
- [ ] Console script `ai-code-reviewer`; keep `python analyzer.py` working as a thin shim during the transition

## Milestone 2 - Configurable rule set

- [ ] Read `[tool.ai-code-reviewer]` from the target repo's `pyproject.toml` (thresholds, enabled rules): matches how ruff/mypy are configured
- [ ] `--select` / `--ignore` rule ids on the CLI
- [ ] Inline suppression `# acr: ignore[RULE]`

## Milestone 3 - More AST checks

- [ ] Too many parameters
- [ ] Cyclomatic complexity (McCabe)
- [ ] Bare `except:` / `except Exception: pass`
- [ ] Mutable default arguments
- [ ] Missing docstring on public functions/classes
- [ ] Unused local variables (simple single-scope version)

## Milestone 4 - Machine-readable output

- [ ] `--format text|json`: other tools can consume results
- [ ] `--format sarif` (SARIF 2.1.0): findings show up in GitHub code scanning
- [ ] Golden-file tests for both formats

## Milestone 5 - Run in other repos' CI

- [ ] Composite GitHub Action (`action.yml`) that installs and runs the tool
- [ ] Example workflow that uploads SARIF with `github/codeql-action/upload-sarif`
- [ ] Release workflow: tag, build sdist/wheel
- [ ] README rewrite: install, configure, rules table, CI usage

## Later / ideas

- Optional LLM-backed summary of findings (behind a flag, no keys in repo)
- Pre-commit hook definition
