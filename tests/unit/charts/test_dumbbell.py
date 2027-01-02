"""Tests of the dumbbell: further conditions on a row, their colours and the limits of what it draws."""

from matplotlib.colors import to_hex
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.errors import MissingColumnError

pytestmark = pytest.mark.unit

BACKENDS = ["matplotlib", "letsplot", "plotnine"]


@pytest.fixture
def agreement() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "population": ["London", "GoiEner", "AusNet"],
            "quarters": [0.23, 0.18, 0.29],
            "own_year": [0.31, 0.31, 0.43],
            "seeds": [0.69, 0.73, 1.00],
        }
    )


def facecolours(figure) -> list[str]:
    """The hex fill of each scatter collection of a matplotlib dumbbell, in the order they were drawn."""
    return [to_hex(collection.get_facecolor()[0]).upper() for collection in figure.axes[0].collections[1:]]


def test_two_conditions_keep_the_grey_and_subject_roles(agreement):
    figure = pw.dumbbell(agreement, "population", "quarters", "own_year", backend="matplotlib")
    assert facecolours(figure) == [pw.OCEAN.grey.upper(), pw.OCEAN.subject.upper()]


def test_a_third_condition_is_a_third_dot_on_every_row_in_the_highlight_colour(agreement):
    figure = pw.dumbbell(agreement, "population", "quarters", "own_year", others=["seeds"], backend="matplotlib")
    assert len(figure.axes[0].collections[-1].get_offsets()) == 3
    assert facecolours(figure)[-1] == pw.OCEAN.highlight.upper()


def test_the_line_of_a_row_spans_its_smallest_to_its_largest_value(agreement):
    figure = pw.dumbbell(agreement, "population", "quarters", "own_year", others=["seeds"], backend="matplotlib")
    segments = np.array(figure.axes[0].collections[0].get_segments())
    starts, ends = segments[:, 0, 0], segments[:, 1, 0]
    assert (starts.tolist(), ends.tolist()) == ([0.23, 0.18, 0.29], [0.69, 0.73, 1.0])


def test_the_line_spans_the_extremes_even_when_the_further_condition_is_the_smallest(agreement):
    low = agreement.assign(seeds=[0.05, 0.05, 0.05])
    figure = pw.dumbbell(low, "population", "quarters", "own_year", others=["seeds"], backend="matplotlib")
    segments = np.array(figure.axes[0].collections[0].get_segments())
    assert segments[:, 0, 0].tolist() == [0.05, 0.05, 0.05]


def test_given_colours_replace_the_roles_one_for_each_condition(agreement):
    figure = pw.dumbbell(
        agreement,
        "population",
        "quarters",
        "own_year",
        others=["seeds"],
        colours=["#111111", "#222222", "#333333"],
        backend="matplotlib",
    )
    assert facecolours(figure) == ["#111111", "#222222", "#333333"]


def test_the_legend_names_every_condition(agreement):
    figure = pw.dumbbell(agreement, "population", "quarters", "own_year", others=["seeds"], backend="matplotlib")
    names = [text.get_text() for text in figure.axes[0].get_legend().get_texts()]
    assert names == ["Quarters", "Own year", "Seeds"]


@pytest.mark.parametrize("backend", BACKENDS)
def test_three_conditions_draw_on_every_engine(agreement, backend, tmp_path):
    figure = pw.dumbbell(agreement, "population", "quarters", "own_year", others=["seeds"], backend=backend)
    assert pw.save(figure, tmp_path / f"three-{backend}.png").stat().st_size > 2000


def test_more_than_four_conditions_are_refused(agreement):
    wide = agreement.assign(a=0.1, b=0.2, c=0.3)
    with pytest.raises(ValueError, match="at most 4"):
        pw.dumbbell(wide, "population", "quarters", "own_year", others=["seeds", "a", "b"], backend="matplotlib")


def test_a_wrong_number_of_colours_is_refused(agreement):
    with pytest.raises(ValueError, match="one for each condition"):
        pw.dumbbell(agreement, "population", "quarters", "own_year", others=["seeds"], colours=["#111111", "#222222"])


def test_a_missing_further_column_is_named(agreement):
    with pytest.raises(MissingColumnError, match="absent"):
        pw.dumbbell(agreement, "population", "quarters", "own_year", others=["absent"])
