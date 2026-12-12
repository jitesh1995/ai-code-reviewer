"""Tests for analyzer.py.

Each test feeds a small, hand-written snippet to the analyzer so the expected
nesting depth or length can be checked by reading the snippet.
"""

import ast
import textwrap
from pathlib import Path

import pytest

import analyzer
from analyzer import analyze_file, analyze_source, main, max_nesting_depth


def depth_of(source: str) -> int:
    """Nesting depth of the first function defined in ``source``."""
    tree = ast.parse(textwrap.dedent(source))
    func = next(n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    return max_nesting_depth(func)


def function_with_lines(n: int, name: str = "f") -> str:
    """A function definition that spans exactly ``n`` lines."""
    body = "\n".join("    x = 1" for _ in range(n - 1))
    return f"def {name}():\n{body}\n"


# --- nesting depth ----------------------------------------------------------


class TestNestingDepth:
    def test_flat_function_has_depth_zero(self):
        assert depth_of("def f():\n    return 1\n") == 0

    def test_single_if_is_depth_one(self):
        assert depth_of("def f(x):\n    if x:\n        pass\n") == 1

    def test_counts_each_block_level(self):
        src = """
        def f(xs):
            for x in xs:
                while x:
                    with open(x) as fh:
                        try:
                            if fh:
                                pass
                        except OSError:
                            pass
        """
        assert depth_of(src) == 5

    def test_sibling_blocks_do_not_add_up(self):
        src = """
        def f(x):
            if x:
                pass
            if x:
                pass
            for i in x:
                pass
        """
        assert depth_of(src) == 1

    def test_elif_chain_counts_as_one_level(self):
        # The AST stores each elif as an If nested in the previous orelse;
        # a naive walk would report depth 4 here.
        src = """
        def f(x):
            if x == 1:
                pass
            elif x == 2:
                pass
            elif x == 3:
                pass
            elif x == 4:
                pass
        """
        assert depth_of(src) == 1

    def test_nesting_inside_elif_is_counted(self):
        src = """
        def f(x):
            if x == 1:
                pass
            elif x == 2:
                for i in x:
                    pass
        """
        assert depth_of(src) == 2

    def test_else_containing_if_is_real_nesting(self):
        # An ``else:`` with more than just an ``if`` inside is a real block.
        src = """
        def f(x):
            if x:
                pass
            else:
                y = 1
                if y:
                    pass
        """
        assert depth_of(src) == 2

    def test_async_blocks_count(self):
        src = """
        async def f(xs):
            async for x in xs:
                async with x:
                    pass
        """
        assert depth_of(src) == 2

    def test_match_statement_counts(self):
        src = """
        def f(x):
            match x:
                case 1:
                    if x:
                        pass
        """
        assert depth_of(src) == 2

    def test_nested_function_body_is_not_counted_for_outer(self):
        src = """
        def outer(x):
            if x:
                def inner():
                    if x:
                        if x:
                            pass
        """
        assert depth_of(src) == 1


# --- issues reported --------------------------------------------------------


class TestIssues:
    def test_clean_code_has_no_issues(self):
        assert analyze_source("def f():\n    return 1\n") == []

    def test_regression_deep_nesting_is_reported(self):
        # Before the fix, depth was computed from the FunctionDef node itself,
        # which is not a block, so this always returned 0 and never fired.
        src = textwrap.dedent(
            """
            def deep(x):
                if x:
                    for i in x:
                        while i:
                            if i:
                                if i:
                                    pass
            """
        )
        assert analyze_source(src) == ["Function 'deep' has high nesting depth (5 levels)"]

    def test_depth_at_threshold_is_allowed(self):
        src = textwrap.dedent(
            """
            def ok(x):
                if x:
                    if x:
                        if x:
                            if x:
                                pass
            """
        )
        assert analyze_source(src) == []

    def test_long_function_is_reported(self):
        assert analyze_source(function_with_lines(51)) == ["Function 'f' is too long (51 lines)"]

    def test_length_at_threshold_is_allowed(self):
        assert analyze_source(function_with_lines(50)) == []

    def test_length_includes_trailing_multiline_expression(self):
        # The old code used the last child's *start* line; end_lineno counts
        # the closing lines of a multi-line call too.
        src = function_with_lines(48) + "    return dict(\n        a=1,\n    )\n"
        assert analyze_source(src) == ["Function 'f' is too long (51 lines)"]

    def test_async_function_is_checked(self):
        src = function_with_lines(60, name="g").replace("def g", "async def g")
        assert analyze_source(src) == ["Function 'g' is too long (60 lines)"]

    def test_methods_and_nested_functions_are_checked(self):
        src = "class C:\n" + textwrap.indent(function_with_lines(55, name="method"), "    ")
        assert analyze_source(src) == ["Function 'method' is too long (55 lines)"]

    def test_thresholds_are_configurable(self):
        src = "def f(x):\n    if x:\n        if x:\n            pass\n"
        assert analyze_source(src, max_nesting_depth=1) == [
            "Function 'f' has high nesting depth (2 levels)"
        ]
        assert analyze_source(src, max_function_length=3) == ["Function 'f' is too long (4 lines)"]

    def test_syntax_error_propagates(self):
        with pytest.raises(SyntaxError):
            analyze_source("def broken(:\n")


# --- file + CLI -------------------------------------------------------------


@pytest.fixture
def write_py(tmp_path: Path):
    def _write(source: str) -> Path:
        path = tmp_path / "sample.py"
        path.write_text(source, encoding="utf-8")
        return path

    return _write


class TestCli:
    def test_analyze_file_reads_from_disk(self, write_py):
        path = write_py(function_with_lines(52))
        assert analyze_file(str(path)) == ["Function 'f' is too long (52 lines)"]

    def test_clean_file_exits_zero(self, write_py, capsys):
        assert main([str(write_py("x = 1\n"))]) == 0
        assert capsys.readouterr().out == "No issues found.\n"

    def test_issues_exit_one(self, write_py, capsys):
        assert main([str(write_py(function_with_lines(51)))]) == 1
        out = capsys.readouterr().out
        assert out.startswith("Issues detected:\n")
        assert "- Function 'f' is too long (51 lines)" in out

    def test_missing_argument_exits_two(self, capsys):
        assert main([]) == 2
        assert "Usage:" in capsys.readouterr().err

    def test_missing_file_exits_two(self, tmp_path, capsys):
        assert main([str(tmp_path / "nope.py")]) == 2
        assert "could not analyze" in capsys.readouterr().err

    def test_syntax_error_exits_two(self, write_py, capsys):
        assert main([str(write_py("def broken(:\n"))]) == 2
        assert "could not analyze" in capsys.readouterr().err

    def test_main_defaults_to_sys_argv(self, write_py, monkeypatch):
        monkeypatch.setattr(analyzer.sys, "argv", ["analyzer.py", str(write_py("x = 1\n"))])
        assert main() == 0
