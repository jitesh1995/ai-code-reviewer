# ai-code-reviewer

[![CI](https://github.com/jitesh1995/ai-code-reviewer/actions/workflows/ci.yml/badge.svg)](https://github.com/jitesh1995/ai-code-reviewer/actions/workflows/ci.yml)

A Python code review tool that uses the standard-library `ast` module and
heuristic analysis to flag code-quality problems. Work in progress: see
[ROADMAP.md](ROADMAP.md) for where it is heading (installable CLI,
configurable rules, JSON/SARIF output, a GitHub Action).

## Features

- **Long function detection**: flags functions longer than 50 lines (measured
  from `def` to the last line of the body).
- **Nesting depth analysis**: flags functions nested more than 4 blocks deep
  (`if`/`for`/`while`/`with`/`try`/`match`, sync and async). `elif` chains
  count as one level, and nested functions are measured on their own.
- **`async def` support**: async functions get the same checks.
- **CI-friendly exit codes**: `0` = no issues, `1` = issues found, `2` = usage
  or parse error.

## Usage

Requires Python 3.10+.

```bash
python analyzer.py path/to/your_script.py
```

Example output:

```text
Issues detected:
- Function 'process' has high nesting depth (5 levels)
```

## Development

```bash
pip install -r requirements-dev.txt
pytest --cov          # tests + branch coverage (gate: 90%)
ruff check . && ruff format --check .
mypy                  # strict mode
```

CI runs these on Python 3.10 and 3.13 for every push and pull request.

## Docs

- [ROADMAP.md](ROADMAP.md): milestones and tasks
- [docs/decisions/](docs/decisions/): architecture decision records
- [docs/LEARNING.md](docs/LEARNING.md): how each change works, with notes for explaining it
