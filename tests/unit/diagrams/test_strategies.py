"""Tests of the layout of the direct and recursive strategies."""

import pytest

from pweza.diagrams import strategies_layout

pytestmark = pytest.mark.unit


def test_the_layout_holds_one_region_named_for_the_strategy():
    for kind in ("direct", "recursive"):
        layout = strategies_layout(kind, width=5.0)
        assert [region.name for region in layout.regions] == [kind]
        assert layout.blocks == () and layout.links == ()


def test_the_region_is_wider_than_tall_and_fits_inside_the_diagram():
    layout = strategies_layout("direct", width=5.0)
    left, bottom, wide, tall = layout.regions[0].box
    assert tall < wide and left + wide <= layout.width and bottom + tall <= layout.height


def test_a_title_adds_a_header_row():
    assert strategies_layout("direct", width=5.0, title="T").height > strategies_layout("direct", width=5.0).height


@pytest.mark.parametrize(("kind", "horizons"), [("mixed", 3), ("direct", 1), ("direct", 6)])
def test_an_unknown_kind_or_too_few_or_many_horizons_is_refused(kind, horizons):
    with pytest.raises(ValueError, match=r"strategy|horizons"):
        strategies_layout(kind, horizons=horizons, width=5.0)
