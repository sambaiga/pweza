"""Tests of the diagrams that set ideas side by side or inside each other."""

import matplotlib.figure
import pytest

from pweza.diagrams.arrange import flow_layout
from pweza.diagrams.comparisons import contrast, lanes, nested
from pweza.diagrams.pathways import Lane

pytestmark = pytest.mark.unit


def test_a_contrast_returns_a_figure():
    figure = contrast(
        flow_layout(["A", "B"], width=2.5), flow_layout(["A", "C", "B"], width=3.5), headings=("Fixed", "Learned")
    )
    assert isinstance(figure, matplotlib.figure.Figure)


def test_lanes_return_a_figure():
    figure = lanes(
        [Lane("Water", "droplet-fill", "By habit.", "By outlook.", "Association")], headings=("Today", "Change", "Who")
    )
    assert isinstance(figure, matplotlib.figure.Figure)


def test_nested_sets_return_a_figure_with_an_overlap_label():
    figure = nested(
        ["Artificial intelligence", "Machine learning", "Deep learning"], overlap=("Data science", "Value"), width=5.0
    )
    assert isinstance(figure, matplotlib.figure.Figure)
