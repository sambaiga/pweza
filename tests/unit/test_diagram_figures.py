"""Tests of the diagram examples of the documentation: each diagram is drawn and fits the width of a page."""

import _diagram_figures
from matplotlib.figure import Figure
import pytest

pytestmark = pytest.mark.unit
NAMES = {
    "diagram-workflow",
    "diagram-split",
    "diagram-gates",
    "diagram-contract",
    "diagram-screening",
    "diagram-overlap",
    "diagram-groups",
    "diagram-recommend",
}


def all_diagrams() -> dict[str, object]:
    """Every diagram of the examples page by name.

    Returns:
        Figure name to figure.
    """
    return {**_diagram_figures.workflow_diagrams(), **_diagram_figures.screening_diagrams()}


def test_every_diagram_of_the_examples_page_is_drawn():
    assert set(all_diagrams()) == NAMES


@pytest.mark.parametrize("name", sorted(NAMES))
def test_a_diagram_is_a_figure_with_something_drawn(name):
    figure = all_diagrams()[name]
    assert isinstance(figure, Figure)
    assert figure.axes[0].patches


def test_the_diagrams_stay_within_the_rendered_width_of_a_page():
    for figure in all_diagrams().values():
        assert isinstance(figure, Figure)
        assert figure.get_size_inches()[0] <= 9.0


def test_the_overlap_prose_numbers_are_the_counts_it_draws():
    counts = _diagram_figures.flagged_counts()
    rules = _diagram_figures.flagged_rules()
    assert sum(counts.values()) == 77
    assert counts[tuple(rules)] == 3
    assert sum(count for members, count in counts.items() if rules[1] in members) == 43
