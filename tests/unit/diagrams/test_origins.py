"""Tests of the layout of the information at a forecast origin."""

import pytest

from pweza.diagrams import information_layout

pytestmark = pytest.mark.unit

SEGMENTS = (("History", "Load"), ("Known future", "Calendar"), ("Unknown", "Load ahead"))


def test_three_segments_follow_one_another_and_fill_the_width():
    layout = information_layout(*SEGMENTS, width=6.0)
    boxes = [block.box for block in layout.blocks]
    assert [block.role for block in layout.blocks] == ["subject", "support", "highlight"]
    assert boxes[0][0] + boxes[0][2] == pytest.approx(boxes[1][0])
    assert boxes[1][0] + boxes[1][2] == pytest.approx(boxes[2][0])
    assert boxes[2][0] + boxes[2][2] == pytest.approx(6.0 - 0.1)


def test_the_origin_line_stands_where_the_history_ends():
    layout = information_layout(*SEGMENTS, width=6.0)
    history = layout.blocks[0].box
    (rule,) = layout.rules
    assert rule.start[0] == pytest.approx(history[0] + history[2]) and rule.dashed


def test_shares_change_the_segment_widths_and_must_sum_to_one():
    layout = information_layout(*SEGMENTS, width=6.0, shares=(0.6, 0.2, 0.2))
    assert layout.blocks[0].box[2] == pytest.approx(0.6 * 5.8)
    with pytest.raises(ValueError, match="sum to one"):
        information_layout(*SEGMENTS, width=6.0, shares=(0.5, 0.2, 0.2))


def test_the_origin_is_named_and_the_notes_are_labels():
    layout = information_layout(*SEGMENTS, width=6.0, origin="Origin t")
    assert {label.text for label in layout.labels} >= {"Origin t", "Load", "Calendar", "Load ahead"}


def test_a_word_longer_than_its_segment_is_refused():
    with pytest.raises(ValueError, match="word"):
        information_layout(*SEGMENTS[:2], ("Unknown", "Extraordinarily"), width=2.0)
