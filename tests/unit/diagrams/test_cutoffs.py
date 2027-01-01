"""Tests of the layout of the lanes of inputs at a forecast origin."""

import pytest

from pweza.diagrams import Track, cutoff_layout

pytestmark = pytest.mark.unit

LANES = [Track("History", "load", "graph-up"), Track("Calendar", "known", "calendar3", after="known")]


def test_the_layout_holds_one_region_and_grows_with_each_lane():
    two = cutoff_layout(LANES, width=7.0)
    three = cutoff_layout(
        [*LANES, Track("Weather", "predicted", "cloud-sun", before="none", after="predicted")], width=7.0
    )
    assert [region.name for region in two.regions] == ["cutoff"]
    assert three.height - two.height == pytest.approx(0.85)


def test_a_title_adds_a_header_row():
    assert cutoff_layout(LANES, width=7.0, title="T").height > cutoff_layout(LANES, width=7.0).height


@pytest.mark.parametrize("count", [1, 6])
def test_too_few_or_many_lanes_are_refused(count):
    with pytest.raises(ValueError, match="between 2 and 5"):
        cutoff_layout(LANES[:1] * count, width=7.0)


def test_an_unknown_state_is_refused_on_either_side_of_the_origin():
    with pytest.raises(ValueError, match="after the cut"):
        cutoff_layout([LANES[0], Track("x", "y", "graph-up", after="maybe")], width=7.0)
    with pytest.raises(ValueError, match="before the cut"):
        cutoff_layout([LANES[0], Track("x", "y", "graph-up", before="predicted")], width=7.0)
