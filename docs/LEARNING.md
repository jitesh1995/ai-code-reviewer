# Learning notes

One section per change: what was built, how it works, and how to explain it in
an interview. Newest first.

---

## 2026-12-11 - Milestone 0: fix the nesting check, add tests and CI

### What was built

- A **bug fix**: the "high nesting depth" check had never fired.
- Two smaller correctness fixes: function length now uses `end_lineno`, and
  `async def` functions are checked too.
- `elif` chains are no longer counted as nesting.
- A **pytest suite** (27 tests, ~97% branch coverage), **ruff** lint/format and
  **mypy --strict** config in `pyproject.toml`.
- A **GitHub Actions CI** workflow that runs all of that on Python 3.10 and 3.13,
  then runs the analyzer on its own source.
- CLI **exit codes**: `0` clean, `1` issues found, `2` usage or parse error.

### How it works, step by step

1. `ast.parse(source)` turns the code into a tree. Each statement is a node:
   `FunctionDef`, `If`, `For`, ...
2. `CodeAnalyzer` subclasses `ast.NodeVisitor`. Calling `visit(tree)` walks the
   tree and calls `visit_<NodeType>` for each node. We define
   `visit_FunctionDef` (and alias `visit_AsyncFunctionDef` to it).
3. **Length**: `node.end_lineno - node.lineno + 1`.
4. **Nesting**: `max_nesting_depth(func)` walks the function's *body*.
   `_depth(node, current)` adds 1 when `node` is a block statement
   (`If/For/While/With/Try/Match`, sync and async). It returns the deepest
   value found among the children. It stops at nested functions, lambdas and
   classes, because the visitor checks those on their own.
5. **`elif`**: Python has no `Elif` node. `if a: ... elif b: ...` is stored as
   `If(test=a, orelse=[If(test=b)])`, so a naive walk sees the `elif` as one
   level deeper. `_is_elif` spots an `orelse` that holds only a single `If` and
   walks it at the parent's level.
6. `main()` returns an exit code instead of only printing, so
   `python analyzer.py file.py` fails a CI step when it finds something.

### The bug (worth knowing in detail)

```python
max_depth = self.get_max_depth(node)        # node is the FunctionDef
...
def get_max_depth(self, node, current_depth=0):
    if not isinstance(node, (ast.If, ast.For, ...)):
        return current_depth                # FunctionDef is not a block -> 0
```

The function returned before it ever looked at the body, so every function
got depth 0. Nothing caught it because there were no tests. The regression
test `test_regression_deep_nesting_is_reported` now pins this down.

### Key lines to look at

- `analyzer.py`: `NESTING_NODES`, `SCOPE_NODES`, `_depth`, `_is_elif`, `main`
- `tests/test_analyzer.py`: `depth_of()` helper, `TestNestingDepth`
- `pyproject.toml`: `[tool.coverage.report] fail_under = 90`, `[tool.mypy] strict`
- `.github/workflows/ci.yml`: the matrix, `permissions: contents: read`, the dogfood step

### Design choices and alternatives

- **Recursive function vs. a second `NodeVisitor` for depth.** A small
  recursive function is easier to follow and to unit test.
  `generic_visit`-based depth tracking needs enter/exit bookkeeping.
- **Only block statements add depth.** Indentation is what makes code hard to
  read. Counting expressions such as nested calls would flag code that is fine.
- **Exit code 1 on findings** is the same as flake8, ruff and pylint, so CI
  systems treat it the usual way. `2` for errors keeps "your code has issues"
  separate from "the tool couldn't run".
- See `docs/decisions/0001-package-layout-and-tooling.md` for the tooling choices.

### Run and verify locally

```bash
pip install -r requirements-dev.txt
pytest --cov                 # 27 passed, coverage >= 90%
ruff check . && ruff format --check .
mypy
python analyzer.py analyzer.py; echo $?   # "No issues found." / 0
```

### Likely interview questions

1. **What is an AST and why use it instead of regex for code analysis?**
   An AST is the parsed structure of the program. Regex sees text, so it gets
   confused by strings, comments and line continuations. The AST sees real
   statements, with line numbers attached.
2. **How did you find and prevent the nesting bug?**
   I wrote characterisation tests for the existing behaviour, and the deep
   nesting case failed. The cause was a guard clause that returned early on
   the `FunctionDef` node itself. I fixed it to walk the body and added a
   named regression test so the bug can't come back silently.
3. **Why does the CI run on two Python versions, and why `permissions: contents: read`?**
   3.10 is the oldest version we support (`ast.Match`) and 3.13 is the newest.
   Testing both catches syntax or stdlib differences. The read-only token
   follows least privilege: a check-only workflow has no reason to write to
   the repo.
