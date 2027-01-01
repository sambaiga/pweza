"""Tests of the shared drawing of a finished layout."""

import matplotlib.figure
import matplotlib.pyplot as plt
import pytest

from pweza.diagrams.arrange import flow_layout
from pweza.diagrams.procedures import Step, procedure_layout
from pweza.diagrams.rendering import render

pytestmark = pytest.mark.unit


def test_render_returns_a_new_figure_when_no_axes_is_given():
    figure = render(flow_layout(["Data", "Model"], width=3.0), style=None, axes=None, origin=(0.0, 0.0), scale=1.0)
    assert isinstance(figure, matplotlib.figure.Figure)


def test_render_draws_onto_the_axes_it_is_given_and_returns_them():
    _, axes = plt.subplots()
    axes.set_xlim(0, 6)
    axes.set_ylim(0, 4)
    drawn = render(flow_layout(["Data", "Model"], width=3.0), style=None, axes=axes, origin=(0.5, 0.5), scale=1.0)
    assert drawn is axes and len(axes.patches) > 0
    plt.close("all")


def test_more_sketches_than_regions_are_refused():
    layout = flow_layout(["Data", "Model"], width=3.0)
    with pytest.raises(ValueError, match="sketches were given"):
        render(layout, style=None, axes=None, origin=(0.0, 0.0), scale=1.0, sketches=[None] * (len(layout.regions) + 1))


def test_a_sketch_receives_the_canvas_and_the_box_of_its_region():
    layout = procedure_layout([Step("gear", "Fit", "Train.", sketch=True), Step("gear", "Use", "Act.")], width=5.0)
    seen = []
    render(
        layout,
        style=None,
        axes=None,
        origin=(0.0, 0.0),
        scale=1.0,
        sketches=[lambda sheet, box: seen.append(box)] + [None] * (len(layout.regions) - 1),
    )
    assert len(seen) == 1
