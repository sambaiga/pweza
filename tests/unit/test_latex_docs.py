"""Tests that the LaTeX guide page shows figures that are kept in the repository, because the docs build has no TeX."""

from pathlib import Path
import re

import pytest

pytestmark = pytest.mark.unit

DOCS = Path(__file__).resolve().parents[2] / "docs"


def test_every_image_of_the_latex_page_is_a_committed_file_and_is_redrawn_by_the_script():
    page = (DOCS / "guide" / "latex.md").read_text(encoding="utf-8")
    names = re.findall(r"\.\./_static/latex/([\w-]+\.svg)", page)
    assert names
    assert all((DOCS / "_static" / "latex" / name).stat().st_size > 1_000 for name in names)
    script = (DOCS / "_latex_figures.py").read_text(encoding="utf-8")
    assert all(f'"{Path(name).stem}"' in script for name in names)


def test_the_committed_latex_figures_are_set_in_computer_modern():
    for path in (DOCS / "_static" / "latex").glob("*.svg"):
        assert "cmr10" in path.read_text(encoding="utf-8") or "CMR" in path.read_text(encoding="utf-8")
