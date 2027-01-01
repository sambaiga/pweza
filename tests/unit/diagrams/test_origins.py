"""Tests of the layout of the lanes of inputs at a forecast origin."""

import pytest

from pweza.diagrams import Input, information_layout

pytestmark = pytest.mark.unit

LANES = [Input("History", "load", "graph-up"), Input("Calendar", "known", "calendar3", after="seen")]


def test_the_layout_holds_one_region_and_grows_with_each_lane():
    two = information_layout(LANES, width=7.0)
    three = information_layout(
        [*LANES, Input("Weather", "forecast", "cloud-sun", before="none", after="forecast")], width=7.0
    )
    assert [region.name for region in two.regions] == ["information"]
    assert three.height - two.height == pytest.approx(0.85)


def test_a_title_adds_a_header_row():
    assert information_layout(LANES, width=7.0, title="T").height > information_layout(LANES, width=7.0).height


@pytest.mark.parametrize("count", [1, 6])
def test_too_few_or_many_lanes_are_refused(count):
    with pytest.raises(ValueError, match="between 2 and 5"):
        information_layout(LANES[:1] * count, width=7.0)


def test_an_unknown_state_is_refused_on_either_side_of_the_origin():
    with pytest.raises(ValueError, match="after the origin"):
        information_layout([LANES[0], Input("x", "y", "graph-up", after="maybe")], width=7.0)
    with pytest.raises(ValueError, match="before the origin"):
        information_layout([LANES[0], Input("x", "y", "graph-up", before="forecast")], width=7.0)
