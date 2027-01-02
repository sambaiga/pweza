"""Tests of the layout and drawing of overlapping sets."""

import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import overlap_layout
from pweza.diagrams.intersections import combinations, normalised_counts, region_name

PAIR = ["Detector A", "Detector B"]
TRIPLE = ["Voltage", "Load shape", "Statistic"]
PAIR_COUNTS = {("Detector A",): 21, ("Detector B",): 14, ("Detector A", "Detector B"): 8}
TRIPLE_COUNTS = {
    ("Voltage",): 18,
    ("Load shape",): 25,
    ("Statistic",): 12,
    ("Voltage", "Load shape"): 9,
    ("Voltage", "Statistic"): 4,
    ("Load shape", "Statistic"): 6,
    ("Voltage", "Load shape", "Statistic"): 3,
}


def count_labels(layout):
    return [label for label in layout.labels if label.text.isdigit()]


def test_two_sets_draw_two_translucent_circles_that_overlap():
    layout = overlap_layout(PAIR, PAIR_COUNTS, width=3.4)
    first, second = layout.shapes
    assert first.opacity < 1.0 and second.opacity < 1.0
    assert first.box[0] + first.box[2] > second.box[0]
    assert first.box[2] == pytest.approx(second.box[2])


def test_every_region_of_three_sets_has_its_count_written_once():
    layout = overlap_layout(TRIPLE, TRIPLE_COUNTS, width=4.2)
    assert sorted(int(label.text) for label in count_labels(layout)) == sorted(TRIPLE_COUNTS.values())


def test_the_count_of_each_region_is_inside_exactly_its_circles():
    layout = overlap_layout(TRIPLE, TRIPLE_COUNTS, width=4.2)
    circles = [
        (shape.box[0] + shape.box[2] / 2, shape.box[1] + shape.box[3] / 2, shape.box[2] / 2) for shape in layout.shapes
    ]
    by_count = {int(label.text): label.position for label in count_labels(layout)}
    for members, count in TRIPLE_COUNTS.items():
        x, y = by_count[count]
        inside = {
            TRIPLE[index] for index, (cx, cy, radius) in enumerate(circles) if (x - cx) ** 2 + (y - cy) ** 2 < radius**2
        }
        assert inside == set(members), f"the count {count} is written in {inside}"


def test_the_name_of_a_set_is_written_with_the_size_of_the_whole_set():
    layout = overlap_layout(TRIPLE, TRIPLE_COUNTS, width=4.2)
    texts = {label.text for label in layout.labels}
    assert "Voltage\n34" in texts and "Load shape\n43" in texts and "Statistic\n25" in texts


def test_a_region_that_is_not_given_counts_zero():
    layout = overlap_layout(PAIR, {("Detector A",): 5, ("Detector B",): 3}, width=3.4)
    assert sorted(label.text for label in count_labels(layout)) == ["0", "3", "5"]


def test_the_keys_may_name_the_sets_in_any_order():
    assert normalised_counts(PAIR, {("Detector B", "Detector A"): 4})[frozenset(PAIR)] == 4


@pytest.mark.parametrize(
    ("sets", "counts", "message"),
    [
        (["a"], {("a",): 1}, "two or three"),
        (["a", "a"], {("a",): 1}, "different names"),
        (["a", "b", "c", "d"], {}, "two or three"),
        (["a", "b"], {("a", "z"): 1}, "not among the sets"),
        (["a", "b"], {(): 1}, "one or more"),
        (["a", "b"], {("a", "a"): 1}, "one or more"),
        (["a", "b"], {("a", "b"): 1, ("b", "a"): 2}, "twice"),
        (["a", "b"], {("a",): -1}, "negative"),
    ],
)
def test_the_inputs_that_cannot_be_drawn_are_refused(sets, counts, message):
    with pytest.raises(ValueError, match=message):
        overlap_layout(sets, counts, width=3.4)


def test_a_name_that_is_too_wide_for_its_circle_is_refused():
    with pytest.raises(ValueError, match="fit"):
        overlap_layout(["Electrification-of-everything-sets", "B"], {("B",): 1}, width=2.0)


def test_two_sets_leave_no_room_below_and_three_do():
    two = overlap_layout(PAIR, PAIR_COUNTS, width=3.4)
    three = overlap_layout(TRIPLE, TRIPLE_COUNTS, width=3.4)
    assert min(label.position[1] for label in two.labels) > 0.3
    assert min(label.position[1] for label in three.labels) < min(shape.box[1] for shape in three.shapes)


def test_the_helpers_name_regions_and_choose_sets_in_order():
    assert region_name(["a", "b", "c"], ["c", "a"]) == "a & c"
    assert combinations(["a", "b", "c"], 2) == [("a", "b"), ("a", "c"), ("b", "c")]


def test_the_public_function_draws_a_figure_and_the_fill_shows_through_the_overlap():
    figure = pw.overlap(PAIR, PAIR_COUNTS)
    assert isinstance(figure, matplotlib.figure.Figure)
    patches = figure.axes[0].patches
    assert len(patches) == 2
    assert all(patch.get_facecolor()[3] < 1.0 for patch in patches)
