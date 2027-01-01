"""A figure of the documentation is embedded on one page only; the gallery catalogue may repeat them."""

from collections import defaultdict
from pathlib import Path
import re

import pytest

pytestmark = pytest.mark.unit
DOCS = Path(__file__).resolve().parents[2] / "docs"
EMBED = re.compile(r"_static/(?:guide|gallery)/([\w-]+\.svg)")
CATALOGUE = {"gallery.rst"}


def embedded_figures() -> dict[str, set[str]]:
    """The pages on which each documentation figure is embedded, the gallery left out.

    Returns:
        Figure file name to the set of pages that embed it.
    """
    pages: dict[str, set[str]] = defaultdict(set)
    for page in [*DOCS.rglob("*.md"), *DOCS.rglob("*.rst")]:
        relative = page.relative_to(DOCS)
        if page.name in CATALOGUE or "_build" in relative.parts:
            continue
        for name in EMBED.findall(page.read_text(encoding="utf-8")):
            pages[name].add(relative.as_posix())
    return pages


def test_every_figure_is_embedded_on_one_page_only():
    repeated = {name: sorted(found) for name, found in embedded_figures().items() if len(found) > 1}
    assert repeated == {}


def test_the_checker_finds_the_figures_of_the_chart_pages():
    assert "fan-letsplot.svg" in embedded_figures()
