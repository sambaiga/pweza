"""Tests of the brackets between the bars of a bar chart."""

import pandas as pd
import pytest

import pweza as pw
from pweza.charts.brackets import GAP, STEP, layout_brackets

CATEGORIES = ["a", "b", "c", "d"]
TOPS = {"a": 4.0, "b": 3.0, "c": 2.0, "d": 1.0}


def test_a_bracket_clears_the_highest_bar_it_spans_and_sits_above_a_lower_pair():
    layout = layout_brackets(TOPS, CATEGORIES, [("c", "d", "p = 0.2")])
    assert layout.labels.loc[0, "x"] == 3.5
    top_line = layout.segments.iloc[1]
    assert top_line["y"] == pytest.approx(2.0 + GAP * 4.0)
    assert top_line["x"] == 3 and top_line["xend"] == 4


def test_an_order_of_the_two_names_does_not_matter():
    forward = layout_brackets(TOPS, CATEGORIES, [("a", "c", "x")])
    backward = layout_brackets(TOPS, CATEGORIES, [("c", "a", "x")])
    pd.testing.assert_frame_equal(forward.segments, backward.segments)


def test_overlapping_brackets_stack_by_a_step_and_separate_ones_do_not():
    overlapping = layout_brackets(TOPS, CATEGORIES, [("a", "b", "1"), ("b", "c", "2")])
    heights = overlapping.segments.iloc[[1, 4]]["y"].tolist()
    assert heights[1] == pytest.approx(heights[0] + STEP * 4.0)
    assert heights[1] > heights[0]
    apart = layout_brackets(TOPS, CATEGORIES, [("a", "b", "1"), ("c", "d", "2")])
    assert apart.segments.iloc[4]["y"] < apart.segments.iloc[1]["y"]


def test_the_top_of_the_layout_is_above_the_highest_label():
    layout = layout_brackets(TOPS, CATEGORIES, [("a", "b", "1"), ("b", "c", "2")])
    assert layout.top > layout.labels["y"].max()


def test_an_unknown_category_and_a_bracket_to_itself_are_refused():
    with pytest.raises(ValueError, match="not a category"):
        layout_brackets(TOPS, CATEGORIES, [("a", "z", "x")])
    with pytest.raises(ValueError, match="named twice"):
        layout_brackets(TOPS, CATEGORIES, [("a", "a", "x")])


@pytest.fixture
def scores() -> pd.DataFrame:
    return pd.DataFrame({"model": ["a", "b", "c"], "nrmse": [9.0, 7.0, 6.0], "upper": [9.5, 7.4, 6.4]})


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_bar_chart_draws_brackets_on_every_engine(scores, backend):
    figure = pw.bar(scores, "model", "nrmse", brackets=[("a", "c", "p < 0.001")], backend=backend)
    assert figure is not None


def test_the_axis_makes_room_for_the_bracket_above_the_highest_bar(scores):
    figure = pw.bar(scores, "model", "nrmse", brackets=[("a", "c", "p < 0.001")], backend="matplotlib")
    assert figure.axes[0].get_ylim()[1] > 9.0 * 1.1


def test_the_bracket_labels_are_written_on_the_matplotlib_axes(scores):
    figure = pw.bar(
        scores, "model", "nrmse", brackets=[("a", "c", "p < 0.001"), ("b", "c", "p = 0.04")], backend="matplotlib"
    )
    assert {text.get_text() for text in figure.axes[0].texts} == {"p < 0.001", "p = 0.04"}


def test_the_brackets_use_the_end_of_the_error_bar_as_the_top_of_a_bar(scores):
    with_bars = pw.bar(
        scores.assign(lower=scores["nrmse"] - 0.4),
        "model",
        "nrmse",
        lower="lower",
        upper="upper",
        brackets=[("a", "b", "x")],
        backend="matplotlib",
    )
    line = with_bars.axes[0].lines[-3:]
    assert max(max(artist.get_ydata()) for artist in line) > 9.5
