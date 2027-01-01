"""Tests of the layout of a hierarchy."""

import itertools

import pytest

from pweza.diagrams import Node, tree_layout
from pweza.diagrams.hierarchies import depth, leaf_count

pytestmark = pytest.mark.unit

TREE = Node("Total", (Node("North", (Node("a"), Node("b"))), Node("South", (Node("c"), Node("d"), Node("e")))))


def test_leaves_and_levels_are_counted():
    assert (leaf_count(TREE), depth(TREE)) == (5, 3)
    assert (leaf_count(Node("one")), depth(Node("one"))) == (1, 1)


def test_every_node_has_a_block_and_every_parent_a_connector_to_each_child():
    layout = tree_layout(TREE, width=6.0)
    assert len(layout.blocks) == 8
    assert sorted(block.text for block in layout.blocks) == sorted(["Total", "North", "South", "a", "b", "c", "d", "e"])


def test_a_parent_is_centred_over_the_span_of_its_children():
    layout = tree_layout(TREE, width=6.0)
    centre = {block.text: block.box[0] + block.box[2] / 2 for block in layout.blocks}
    assert centre["North"] == pytest.approx((centre["a"] + centre["b"]) / 2)
    assert centre["South"] == pytest.approx((centre["c"] + centre["e"]) / 2)
    assert centre["Total"] == pytest.approx((centre["North"] + centre["South"]) / 2)


def test_the_levels_stand_one_under_another_and_leaves_never_overlap():
    layout = tree_layout(TREE, width=6.0)
    bottoms = {block.text: block.box[1] for block in layout.blocks}
    assert bottoms["Total"] > bottoms["North"] > bottoms["a"]
    leaves = sorted((block for block in layout.blocks if block.text in "abcde"), key=lambda block: block.box[0])
    assert all(left.box[0] + left.box[2] <= right.box[0] for left, right in itertools.pairwise(leaves))


def test_a_single_child_needs_no_horizontal_bar():
    layout = tree_layout(Node("Total", (Node("Only"),)), width=3.0)
    assert len(layout.rules) == 2


def test_too_many_leaves_or_levels_and_a_long_word_are_refused():
    many = Node("Total", tuple(Node(f"n{index}") for index in range(9)))
    with pytest.raises(ValueError, match="at most 8 leaves"):
        tree_layout(many, width=9.0)
    deep = Node("a", (Node("b", (Node("c", (Node("d", (Node("e"),)),)),)),))
    with pytest.raises(ValueError, match="at most 4 levels"):
        tree_layout(deep, width=6.0)
    with pytest.raises(ValueError, match="word"):
        tree_layout(Node("Total", (Node("Extraordinarily"), Node("b"))), width=2.0)


def test_a_title_adds_a_header_row():
    assert tree_layout(TREE, width=6.0, title="T").height > tree_layout(TREE, width=6.0).height


ICONS = Node(
    "Total",
    (Node("A", (Node("a", icon="house"), Node("b", icon="house")), icon="plug"),),
    icon="lightning-charge",
)


def test_a_node_with_an_icon_is_a_disc_solid_for_a_leaf_and_ringed_for_a_parent():
    layout = tree_layout(ICONS, width=5.0)
    assert len(layout.blocks) == 0 and len(layout.badges) == 4
    assert sorted(badge.filled for badge in layout.badges) == [False, False, True, True]


def test_named_levels_are_written_at_the_left_in_place_of_node_names():
    layout = tree_layout(ICONS, width=5.0, levels=("Top", "Middle", "Bottom"))
    texts = {label.text: label.position for label in layout.labels}
    assert set(texts) == {"Top", "Middle", "Bottom"}
    assert texts["Top"][1] > texts["Middle"][1] > texts["Bottom"][1]
    assert all(badge.centre[0] > texts["Top"][0] + 0.5 for badge in layout.badges)


def test_without_levels_each_disc_carries_its_name_under_it():
    layout = tree_layout(ICONS, width=5.0)
    assert {label.text for label in layout.labels} == {"Total", "A", "a", "b"}


def test_the_levels_must_match_the_depth():
    with pytest.raises(ValueError, match="3 levels"):
        tree_layout(ICONS, width=5.0, levels=("Top", "Bottom"))
