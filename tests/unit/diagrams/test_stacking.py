"""Tests of stacking layouts into one."""

import pytest

from pweza.diagrams import Layout, stack_layouts
from pweza.diagrams.arrange import TITLE_SPACE
from pweza.diagrams.components import Block, Label

pytestmark = pytest.mark.unit


def part(width: float, height: float, title: str | None = None) -> Layout:
    return Layout((Block((0.1, 0.1, 0.5, 0.3), "a"),), (), width, height, title)


def test_the_stack_is_as_wide_as_the_widest_and_as_tall_as_the_parts_and_gaps():
    stacked = stack_layouts([part(2.0, 1.0), part(3.0, 1.5)], gap=0.5)
    assert (stacked.width, stacked.height) == (3.0, 3.0)


def test_the_first_part_is_at_the_top_and_the_second_under_it():
    stacked = stack_layouts([part(2.0, 1.0), part(2.0, 1.0)], gap=0.25)
    tops = sorted(block.box[1] for block in stacked.blocks)
    assert tops == pytest.approx([0.1, 1.35])


def test_only_the_first_title_stays_a_title_and_a_later_one_becomes_a_bold_heading_label():
    stacked = stack_layouts([part(2.0, 1.2, "First"), part(2.0, 1.2, "Second")])
    assert stacked.title == "First"
    headings = [label for label in stacked.labels if label.text == "Second"]
    assert len(headings) == 1 and headings[0].bold and headings[0].align == "left"


def test_a_later_part_gives_up_the_space_kept_for_its_title():
    plain = stack_layouts([part(2.0, 1.0), part(2.0, 1.0)], gap=0.0).height
    titled = stack_layouts([part(2.0, 1.0), part(2.0, 1.0, "Second")], gap=0.0).height
    assert titled < plain
    assert titled == pytest.approx(plain - TITLE_SPACE + 0.32)


def test_every_component_of_every_part_is_kept():
    labelled = Layout((), (), 2.0, 1.0, labels=(Label((0.5, 0.5), "x", "ink", 0.0, False, "center", "center"),))
    stacked = stack_layouts([labelled, labelled])
    assert len(stacked.labels) == 2


def test_stacking_nothing_is_refused():
    with pytest.raises(ValueError, match="at least one"):
        stack_layouts([])
