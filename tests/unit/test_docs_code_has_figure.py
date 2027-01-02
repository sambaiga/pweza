"""Every drawing example of the documentation is followed by the figure it draws."""

from pathlib import Path
import re

DOCS = Path(__file__).resolve().parents[2] / "docs"
CODE = re.compile(r"```python\n(.*?)```", re.DOTALL)
DRAWS = re.compile(r"\bpw\.(?!use\b|using\b|preset\b|current_|shared_limits\b)\w+\(")
SHOWS = ("```{image}", "```{figure}", "::::{grid", "```{eval-rst}")
SETUP = {
    # (page, first line of the block): why the block shows no figure
    ("guide/charts.md", "pw.chart("): "a signature, not a call",
    ("guide/charts.md", "from pweza.style import DEFAULT_ASPECTS"): "a preset change, drawn by the later examples",
    ("guide/diagrams.md", "import matplotlib.pyplot as plt"): "an import for the layout example below it",
    ("guide/tables.md", "pw.metrics("): "shown by the table above it",
    ("guide/tables.md", "pw.table("): "shown by the table after the next block",
    ("guide/tables.md", "import pweza as pw"): "the first tables are the raw HTML below",
    ("guide/style.md", 'pw.use("pweza")  # a preset'): "a setting, not a figure",
    ("guide/utilities.md", "import pweza as pw"): "values, not a figure",
    ("guide/latex.md", 'pw.save(figure, "net-load.pdf")'): "saves the figure drawn above it",
    (
        "getting-started/quickstart.md",
        'pw.line(frame, "hour", "load", backend="matplotlib")  # one chart',
    ): "engine switch",
    ("guide/engines.md", 'pw.line(frame, "x", "y", backend="plotnine")  # for one call'): "engine switch",
}


def blocks_without_figure(page: Path) -> list[str]:
    """The first lines of the drawing blocks of a page that no figure follows.

    Args:
        page: A Markdown page of the documentation.

    Returns:
        The first line of each such block.
    """
    text = page.read_text()
    missing = []
    for match in CODE.finditer(text):
        code = match.group(1)
        if not DRAWS.search(code) or code.lstrip().startswith("import"):
            continue
        following = text[match.end() :].lstrip("\n")
        if following.startswith(SHOWS):
            continue
        missing.append(code.strip().splitlines()[0])
    return missing


def test_every_drawing_example_is_followed_by_its_figure():
    missing = []
    for page in sorted(DOCS.rglob("*.md")):
        relative = page.relative_to(DOCS).as_posix()
        if relative.startswith(("api/", "changelog")):
            continue
        missing += [f"{relative}: {line}" for line in blocks_without_figure(page) if (relative, line) not in SETUP]
    assert not missing, "examples without a figure after them:\n" + "\n".join(missing)


def test_the_setup_list_names_blocks_that_exist():
    for relative, line in SETUP:
        assert line in (DOCS / relative).read_text(), f"{relative}: {line}"
