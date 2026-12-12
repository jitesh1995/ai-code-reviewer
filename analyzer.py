"""Heuristic Python code reviewer built on the standard-library ``ast`` module.

The analyzer parses a file into an abstract syntax tree (AST) and walks it with
an ``ast.NodeVisitor``. Each check looks at function definitions and records a
human-readable issue when a threshold is exceeded.
"""

from __future__ import annotations

import ast
import sys

DEFAULT_MAX_FUNCTION_LENGTH = 50
DEFAULT_MAX_NESTING_DEPTH = 4

# Statements that open a new indented block. Each one a reader has to keep in
# their head adds one level of nesting.
NESTING_NODES: tuple[type[ast.AST], ...] = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
    ast.Match,
)
if sys.version_info >= (3, 11):  # ``try/except*`` exists only on 3.11+
    NESTING_NODES += (ast.TryStar,)

# Nested functions, lambdas and classes are analysed on their own when the
# visitor reaches them, so their bodies must not count towards the outer
# function's depth.
SCOPE_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)


class CodeAnalyzer(ast.NodeVisitor):
    def __init__(
        self,
        max_function_length: int = DEFAULT_MAX_FUNCTION_LENGTH,
        max_nesting_depth: int = DEFAULT_MAX_NESTING_DEPTH,
    ) -> None:
        self.max_function_length = max_function_length
        self.max_nesting_depth = max_nesting_depth
        self.issues: list[str] = []

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        # end_lineno (Python 3.8+) is the last line of the whole definition,
        # including a trailing multi-line expression or docstring.
        end = node.end_lineno or node.lineno
        length = end - node.lineno + 1
        if length > self.max_function_length:
            self.issues.append(f"Function '{node.name}' is too long ({length} lines)")

        max_depth = max_nesting_depth(node)
        if max_depth > self.max_nesting_depth:
            self.issues.append(
                f"Function '{node.name}' has high nesting depth ({max_depth} levels)"
            )
        self.generic_visit(node)

    # ``async def`` produces a different node type but the same checks apply.
    visit_AsyncFunctionDef = visit_FunctionDef


def max_nesting_depth(func: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Return the deepest level of block nesting inside ``func``'s body.

    A function whose body contains no blocks has depth 0; ``if`` inside a
    ``for`` has depth 2.
    """
    return max((_depth(child, 0) for child in func.body), default=0)


def _depth(node: ast.AST, current: int) -> int:
    if isinstance(node, SCOPE_NODES):
        return current

    if isinstance(node, NESTING_NODES):
        current += 1
        if isinstance(node, ast.If) and _is_elif(node):
            # ``elif`` is stored as an If inside the parent's ``orelse``. It
            # sits at the same indentation as the ``if``, so walk it at the
            # parent's level instead of one deeper.
            deepest = max((_depth(c, current) for c in node.body), default=current)
            return max(deepest, _depth(node.orelse[0], current - 1))

    return max(
        (_depth(child, current) for child in ast.iter_child_nodes(node)),
        default=current,
    )


def _is_elif(node: ast.If) -> bool:
    return len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If)


def analyze_source(source: str, filename: str = "<string>", **thresholds: int) -> list[str]:
    """Analyze Python source text and return a list of issues."""
    tree = ast.parse(source, filename=filename)
    analyzer = CodeAnalyzer(**thresholds)
    analyzer.visit(tree)
    return analyzer.issues


def analyze_file(filename: str, **thresholds: int) -> list[str]:
    """
    Analyze the given Python file and return a list of issues.
    Issues include long functions and deeply nested control flow.
    """
    with open(filename, encoding="utf-8") as f:
        code = f.read()
    return analyze_source(code, filename=filename, **thresholds)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Exit codes: 0 clean, 1 issues found, 2 usage/parse error.

    A non-zero exit code on findings is what lets a CI job fail the build.
    """
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("Usage: python analyzer.py <file.py>", file=sys.stderr)
        return 2

    file_path = args[0]
    try:
        issues = analyze_file(file_path)
    except (OSError, SyntaxError) as exc:
        print(f"Error: could not analyze {file_path}: {exc}", file=sys.stderr)
        return 2

    if not issues:
        print("No issues found.")
        return 0
    print("Issues detected:")
    for issue in issues:
        print(f"- {issue}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
