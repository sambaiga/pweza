"""A code block in the documentation fits the width of the page, so it never scrolls sideways."""

from pathlib import Path
import re

import pytest

pytestmark = pytest.mark.integration

WIDTH = 72
FENCE = re.compile(r"^```(python|bash|console|shell|text)?\s*$")
CHECKED = {"python", "bash", "console", "shell", "text"}  # a directive such as an image is not code


def long_code_lines(page: Path) -> list[tuple[int, str]]:
    """The lines of code in a page that are longer than the page allows.

    Args:
        page: A Markdown page.

    Returns:
        The line number and text of each code line longer than ``WIDTH``, in blocks of code and not in directives.
    """
    found: list[tuple[int, str]] = []
    language: str | None = None
    for number, line in enumerate(page.read_text().splitlines(), start=1):
        if line.startswith("```"):
            if language is not None:
                language = None
            else:
                opened = FENCE.match(line)
                language = (opened.group(1) or "text") if opened else "other"
            continue
        if language in CHECKED and len(line) > WIDTH:
            found.append((number, line))
    return found


def test_no_line_of_code_in_the_docs_is_wider_than_the_page():
    docs = Path(__file__).resolve().parents[2] / "docs"
    pages = [page for page in docs.rglob("*.md") if "_build" not in page.parts]
    wide = {str(page.relative_to(docs)): long_code_lines(page) for page in pages}
    assert {name: lines for name, lines in wide.items() if lines} == {}


def test_the_checker_finds_a_wide_line_in_a_code_block_and_ignores_one_in_a_directive(tmp_path):
    page = tmp_path / "page.md"
    page.write_text(
        "```python\n" + "x = 1  # " + "a" * 90 + "\n```\n\n```{image} f.svg\n:alt: " + "b" * 120 + "\n```\n"
    )
    assert [number for number, _ in long_code_lines(page)] == [2]
