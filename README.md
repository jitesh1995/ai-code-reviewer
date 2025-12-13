# ai-code-reviewer

AI-powered code review tool using Python AST and heuristic analysis for code quality and best practices. Work in progress.

## Features

- **Long function detection**: Flags functions that exceed a configurable number of lines (default: 50).
- **Nesting depth analysis**: Highlights functions with deep nesting of control flow statements.
- **Command-line usage**: Analyze any Python file via the command line.

## Usage

Run the analyzer with Python 3 and pass the path to the file you want to analyze:

```bash
python analyzer.py path/to/your_script.py
```

If any issues are detected, they will be printed in a structured format. Otherwise, you'll see "No issues found.".

## Future improvements

- Add more heuristics for common code smells.
- Integrate with CI/CD pipelines for automatic code checks.
- Provide a web interface for interactive analysis.
