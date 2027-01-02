"""Tests of the layout and drawing of a checklist."""

import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import checklist_layout


def test_each_item_gets_one_mark_and_one_label_in_order_from_the_top():
    layout = checklist_layout(["a", "b", "c"], [True, False, True], width=3.0)
    assert [label.text for label in layout.labels] == ["a", "b", "c"]
    heights = [badge.centre[1] for badge in layout.badges]
    assert heights == sorted(heights, reverse=True)


def test_an_item_that_holds_has_a_tick_and_one_that_does_not_has_a_muted_cross():
    layout = checklist_layout(["a", "b"], [True, False], width=3.0)
    tick, cross = layout.badges
    assert (tick.icon, tick.role) == ("check-lg", "subject")
    assert (cross.icon, cross.role) == ("x-lg", "muted")
    assert [label.tone for label in layout.labels] == ["ink", "muted"]


def test_a_title_adds_room_above_the_rows():
    plain = checklist_layout(["a"], [True], width=3.0)
    titled = checklist_layout(["a"], [True], width=3.0, title="Heading")
    assert titled.height > plain.height


@pytest.mark.parametrize(
    ("items", "passed", "message"),
    [
        ([], [], "between 1 and 8"),
        (list("abcdefghi"), [True] * 9, "between 1 and 8"),
        (["a", "b"], [True], "passed has 1"),
    ],
)
def test_a_bad_count_or_length_is_refused(items, passed, message):
    with pytest.raises(ValueError, match=message):
        checklist_layout(items, passed)


def test_checklist_draws_a_figure():
    assert isinstance(pw.checklist(["a"], [True], title="T"), matplotlib.figure.Figure)
