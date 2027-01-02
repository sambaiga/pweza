"""Tests that the documentation names every public function of the library, so that nothing ships without an example."""

from pathlib import Path
import re

import numpy as np
import pytest

import pweza as pw
from pweza import axes, densities, palette, sizes
import pweza.diagrams as diagrams

pytestmark = pytest.mark.unit
DOCS = Path(__file__).resolve().parents[2] / "docs"
TYPING_NAMES = {"Sequence", "NormalDist"}


def prose() -> str:
    """The text of every documentation page that is not the API reference or the changelog.

    Returns:
        The pages, joined.
    """
    pages = [
        page
        for page in DOCS.rglob("*.md")
        if "_build" not in page.parts and "api" not in page.parts and page.name != "changelog.md"
    ]
    return "\n".join(page.read_text(encoding="utf-8") for page in pages)


@pytest.mark.parametrize("module", [pw, diagrams], ids=["pweza", "pweza.diagrams"])
def test_every_public_name_of_the_library_appears_in_the_documentation(module):
    text = prose()
    names = [name for name in module.__all__ if callable(getattr(module, name))]
    missing = [name for name in names if name not in TYPING_NAMES and not re.search(rf"\b{name}\b", text)]
    assert not missing


def test_the_utility_values_the_page_quotes_are_the_values_computed():
    peaks = np.array([4.8, 5.1, 5.3, 5.9, 6.2, 6.4, 7.0, 7.4, 8.1])
    grid = densities.density_grid(peaks)
    assert densities.silverman_bandwidth(peaks) == pytest.approx(0.64, abs=0.005)
    assert np.trapezoid(densities.gaussian_density(peaks, grid), grid) == pytest.approx(1.0, abs=0.01)
    assert axes.round_step(37.0) == 10.0
    assert axes.integer_ticks(0, 10, 5) == (0.0, 2.0, 4.0, 6.0, 8.0, 10.0)
    assert axes.log_limits([0.02, 3.0]).ticks == (0.01, 0.1, 1.0, 10.0)
    assert axes.resolve_ticks("hours") == (0.0, 6.0, 12.0, 18.0, 24.0)
    assert axes.tick_text([2024, 2025]) == ["2024", "2025"]
    assert palette.check_hex("#0369a1") == "#0369A1"
    assert palette.rgb_to_hex(palette.hex_to_rgb("#0369A1")) == "#0369A1"
    assert palette.lighten_to_contrast("#0369A1", "#0F172A", 4.5) == "#3186C0"
    assert sizes.figure_size("column") == (6.3, 3.89) and sizes.figure_size("slide") == (10.0, 5.0)
    assert sizes.type_scale("slide") == pytest.approx(1.59, abs=0.005)
