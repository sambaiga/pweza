"""Tests of drawing stacked layouts on one figure."""

import matplotlib
import pytest

import pweza as pw
from pweza.diagrams import Layout, Station, Waypoint, chain_layout, progression_layout

matplotlib.use("Agg")
pytestmark = pytest.mark.unit


def parts() -> list[Layout]:
    return [
        chain_layout(
            [Station("Factory", picture="factory", quantity="Orders", unit="units"), Station("Shop", picture="shop")],
            width=5.0,
            title="Chain",
        ),
        progression_layout(
            [Waypoint("Short", "Weeks", "truck"), Waypoint("Long", "Years", "building")], width=5.0, title="Horizon"
        ),
    ]


def test_a_composed_figure_is_as_tall_as_its_parts():
    figure = pw.compose(parts(), gap=0.2)
    assert figure.get_size_inches()[1] > max(part.height for part in parts())


def test_a_composed_figure_shows_both_headings():
    figure = pw.compose(parts())
    texts = {text.get_text() for text in figure.axes[0].texts}
    assert {"Chain", "Horizon"} <= texts


def test_a_composed_figure_draws_onto_an_axes_the_caller_owns():
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots()
    axes.set_xlim(0, 10)
    axes.set_ylim(0, 10)
    assert pw.compose(parts(), axes=axes, scale=1.0) is axes
    plt.close(figure)
