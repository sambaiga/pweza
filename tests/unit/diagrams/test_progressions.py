"""Tests of the layout of forecast horizons."""

import pytest

from pweza.diagrams import Waypoint, progression_layout

pytestmark = pytest.mark.unit

TERMS = [
    Waypoint("Short term", "Weeks", "truck"),
    Waypoint("Medium term", "Months: materials", "gear"),
    Waypoint("Long", "Years", "building"),
]


def test_each_term_has_a_ring_a_name_and_a_use_in_order_from_left_to_right():
    layout = progression_layout(TERMS, width=6.0)
    xs = [badge.centre[0] for badge in layout.badges]
    assert xs == sorted(xs) and len(xs) == 3
    assert {label.text for label in layout.labels} >= {"Short term", "Medium term", "Long", "Weeks", "Years"}


def test_the_line_runs_between_the_rings_and_ends_in_an_arrow_after_the_last():
    layout = progression_layout(TERMS, width=6.0)
    assert len(layout.rules) == 3 and len(layout.links) == 1
    assert layout.links[0].points[0][0] > layout.badges[-1].centre[0]


def test_the_rings_stand_on_one_height_above_the_names():
    layout = progression_layout(TERMS, width=6.0)
    heights = {badge.centre[1] for badge in layout.badges}
    assert len(heights) == 1
    (height,) = heights
    assert all(label.position[1] < height for label in layout.labels)


def test_a_title_adds_a_header_row():
    assert progression_layout(TERMS, width=6.0, title="T").height > progression_layout(TERMS, width=6.0).height


@pytest.mark.parametrize("count", [1, 6])
def test_too_few_or_many_terms_are_refused(count):
    with pytest.raises(ValueError, match="between 2 and 5"):
        progression_layout(TERMS[:1] * count, width=6.0)


def test_a_word_longer_than_its_column_is_refused():
    with pytest.raises(ValueError, match="word"):
        progression_layout([Waypoint("Extraordinarily", "x", "truck"), TERMS[0]], width=2.0)
