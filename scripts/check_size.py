"""Fail when a module or a function in ``pweza`` grows past its size limit.

A module may hold at most ``MAX_MODULE_LINES`` lines and a function at most ``MAX_FUNCTION_LINES`` lines, counting
the signature and the docstring. A module or function that must exceed a limit is listed in ``MODULE_BASELINE`` or
``FUNCTION_BASELINE`` with its size: it may shrink but not grow. Both are empty because nothing exceeds a limit.

Exit status is 0 when nothing is over its limit, 1 otherwise.
"""

import ast
from pathlib import Path
import sys

MAX_MODULE_LINES = 1000
MAX_FUNCTION_LINES = 150

MODULE_BASELINE: dict[str, int] = {}
FUNCTION_BASELINE: dict[str, int] = {}


def function_sizes(tree: ast.Module) -> dict[str, int]:
    r"""Measure every function and method of a module.

    Args:
        tree: Parsed module.

    Returns:
        Line count of each function, keyed by its dotted name inside the module.

    Examples:
        >>> function_sizes(ast.parse("def f():\n    return 1\n"))
        {'f': 2}
    """
    sizes: dict[str, int] = {}

    def visit(node: ast.AST, prefix: str) -> None:
        """Record the functions under a node, naming a nested one by its parents.

        Args:
            node: The node to search.
            prefix: The dotted name of the parents, with a trailing dot.
        """
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.FunctionDef | ast.AsyncFunctionDef):
                name = f"{prefix}{child.name}"
                sizes[name] = (child.end_lineno or child.lineno) - child.lineno + 1
                visit(child, f"{name}.")
            elif isinstance(child, ast.ClassDef):
                visit(child, f"{prefix}{child.name}.")

    visit(tree, "")
    return sizes


def find_violations(root: Path, paths: list[Path]) -> list[str]:
    """List the modules and functions that exceed their limit.

    Args:
        root: Repository root, used to name files relative to it.
        paths: Python files to check.

    Returns:
        One message per violation.
    """
    problems: list[str] = []
    for path in paths:
        name = path.relative_to(root).as_posix()
        source = path.read_text(encoding="utf-8")
        lines = len(source.splitlines())
        limit = max(MAX_MODULE_LINES, MODULE_BASELINE.get(name, 0))
        if lines > limit:
            problems.append(f"{name}: {lines} lines, over the limit of {limit}")
        for function, size in function_sizes(ast.parse(source)).items():
            limit = max(MAX_FUNCTION_LINES, FUNCTION_BASELINE.get(f"{name}::{function}", 0))
            if size > limit:
                problems.append(f"{name}::{function}: {size} lines, over the limit of {limit}")
    return problems


def main(argv: list[str]) -> int:
    """Check the files named on the command line, or every module of ``pweza``.

    Args:
        argv: File paths, possibly empty.

    Returns:
        ``0`` when nothing is over its limit, ``1`` otherwise.
    """
    root = Path(__file__).resolve().parents[1]
    paths = [Path(arg).resolve() for arg in argv] or sorted((root / "pweza").rglob("*.py"))
    paths = [path for path in paths if path.is_relative_to(root / "pweza")]
    problems = find_violations(root, paths)
    for problem in problems:
        sys.stdout.write(f"{problem}\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
