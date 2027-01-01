"""Tests of the pictograms: every name draws, stands on the ground line and scales with its height."""

import matplotlib
import pytest

from pweza.choices import PICTOGRAM_NAMES
from pweza.diagrams.components import Glyph, Pictogram
from pweza.diagrams.pictograms import PICTOGRAMS, Brush, draw_pictogram
from pweza.diagrams.sheet import canvas
from pweza.style import OCEAN_STYLE

matplotlib.use("Agg")
pytestmark = pytest.mark.unit

HEIGHT = 0.5


def drawn(name: str, height: float = HEIGHT):
    sheet = canvas(2.0, 1.0, style=OCEAN_STYLE)
    draw_pictogram(sheet.axes, OCEAN_STYLE, (1.0, 0.2), name, height)
    return sheet.axes


@pytest.mark.parametrize("name", PICTOGRAM_NAMES)
def test_every_pictogram_draws_something_on_the_axes(name):
    axes = drawn(name)
    assert axes.patches or axes.lines or axes.texts


@pytest.mark.parametrize("name", ["crates", "factory", "warehouse", "shop", "house", "solar-house"])
def test_a_building_stands_on_its_base_and_stays_within_its_height(name):
    axes = drawn(name)
    bottoms, tops = [], []
    for patch in axes.patches:
        extent = patch.get_extents().transformed(axes.transData.inverted())
        bottoms.append(extent.y0)
        tops.append(extent.y1)
    assert min(bottoms) >= 0.2 - 0.02
    assert max(tops) <= 0.2 + HEIGHT * 1.05


def test_a_taller_pictogram_is_proportionally_taller():
    def span(height: float) -> float:
        axes = drawn("factory", height)
        extents = [patch.get_extents().transformed(axes.transData.inverted()) for patch in axes.patches]
        return max(e.y1 for e in extents) - min(e.y0 for e in extents)

    assert span(0.8) / span(0.4) == pytest.approx(2.0, rel=0.05)


def test_an_unknown_pictogram_is_refused_with_the_names():
    with pytest.raises(ValueError, match="crates"):
        draw_pictogram(canvas(1.0, 1.0, style=OCEAN_STYLE).axes, OCEAN_STYLE, (0.5, 0.2), "castle", 0.4)


def test_the_brush_places_a_unit_point_by_the_base_and_the_height():
    sheet = canvas(1.0, 1.0, style=OCEAN_STYLE)
    brush = Brush(sheet.axes, OCEAN_STYLE, (0.5, 0.1), 0.4, "support")
    assert brush.point(0.5, 1.0) == pytest.approx((0.7, 0.5))


def test_a_pictogram_and_a_glyph_move_and_scale_with_their_layout():
    assert Pictogram((1.0, 2.0), "house", 0.5).transformed(2.0, 1.0, 0.0) == Pictogram((3.0, 4.0), "house", 1.0)
    assert Glyph((1.0, 2.0), "truck", "ink", 9.0).transformed(2.0, 1.0, 0.0) == Glyph((3.0, 4.0), "truck", "ink", 9.0)


def test_the_names_of_the_choices_are_the_pictograms_that_can_be_drawn():
    assert tuple(PICTOGRAMS) == PICTOGRAM_NAMES
