import matplotlib.figure
import pytest

import pweza as pw
from pweza.diagrams import nested_layout

LEVELS = ["Artificial intelligence", "Machine learning", "Deep learning"]


def test_every_circle_sits_inside_the_one_around_it_on_a_common_baseline():
    layout = nested_layout(LEVELS, width=4.0)
    for outer, inner in zip(layout.shapes, layout.shapes[1:], strict=False):
        assert inner.box[2] < outer.box[2]
        assert inner.box[0] > outer.box[0] and inner.box[0] + inner.box[2] < outer.box[0] + outer.box[2]
        assert inner.box[1] == pytest.approx(outer.box[1])


def test_inner_circles_are_darker():
    layout = nested_layout(LEVELS, width=4.0)
    tints = [shape.tint for shape in layout.shapes if shape.tint is not None]
    assert len(tints) == 3 and tints == sorted(tints, reverse=True)


def test_an_overlapping_set_overlaps_the_outer_circle_without_being_inside_it():
    layout = nested_layout(LEVELS, width=5.0, overlap=("Data science", "Extracts value"))
    outer, overlapping = layout.shapes[0], layout.shapes[-1]
    assert overlapping.role == "highlight"
    assert overlapping.box[0] < outer.box[0] + outer.box[2] < overlapping.box[0] + overlapping.box[2]
    assert overlapping.box[0] + overlapping.box[2] <= 5.0


@pytest.mark.parametrize("levels", [["One"], LEVELS * 2])
def test_between_two_and_five_levels_are_drawn(levels):
    with pytest.raises(ValueError, match="between 2 and 5 levels"):
        nested_layout(levels, width=4.0)


def test_a_name_wider_than_its_circle_is_refused():
    with pytest.raises(ValueError, match="does not fit a circle"):
        nested_layout(["Outer", "Inner", "Extraordinarilylongname"], width=2.0)


def test_the_builder_draws_a_figure():
    assert isinstance(pw.nested(LEVELS, overlap=("Data science", "Value"), title="Sets"), matplotlib.figure.Figure)
