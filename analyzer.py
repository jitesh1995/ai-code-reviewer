import ast
import sys

class CodeAnalyzer(ast.NodeVisitor):
    def __init__(self):
        self.issues = []

    def visit_FunctionDef(self, node):
        # Compute the length of the function by tracking line numbers
        start = node.lineno
        end = max(getattr(child, 'lineno', start) for child in ast.walk(node))
        length = end - start + 1
        if length > 50:
            self.issues.append(f"Function '{node.name}' is too long ({length} lines)")
        # Determine the maximum nesting depth within the function
        max_depth = self.get_max_depth(node)
        if max_depth > 4:
            self.issues.append(f"Function '{node.name}' has high nesting depth ({max_depth} levels)")
        self.generic_visit(node)

    def get_max_depth(self, node, current_depth=0):
        # Only increase depth for control flow constructs
        if not isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
            return current_depth
        depths = []
        for child in ast.iter_child_nodes(node):
            depths.append(self.get_max_depth(child, current_depth + 1))
        return max([current_depth + 1] + depths)

def analyze_file(filename):
    """
    Analyze the given Python file and return a list of issues.
    Issues include long functions and deeply nested control flow.
    """
    with open(filename, 'r', encoding='utf-8') as f:
        code = f.read()
    tree = ast.parse(code)
    analyzer = CodeAnalyzer()
    analyzer.visit(tree)
    return analyzer.issues

if __name__ == "__main__":
    # When run from the command line, analyze the provided file
    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <file.py>")
    else:
        file_path = sys.argv[1]
        issues = analyze_file(file_path)
        if not issues:
            print("No issues found.")
        else:
            print("Issues detected:")
            for issue in issues:
                print(f"- {issue}")
