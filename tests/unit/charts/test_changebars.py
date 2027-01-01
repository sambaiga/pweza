"""Tests of the change chart: order, colour roles, printed values and axis."""

import pandas as pd
import pytest

import pweza as pw
from pweza.charts.changebars import MINUS, percent, tick_text
from pweza.errors import MissingColumnError

pytestmark = pytest.mark.unit


def changes() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "model": ["persistence", "linear", "forest", "neural", "transformer", "proposed"],
            "change": [0.0, -0.12, -0.2, -0.27, 0.04, -0.38],
        }
    )


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (-0.123, f"{MINUS}12%"),
        (0.04, "+4%"),
        (0.0, "0%"),
        (-0.047, f"{MINUS}5%"),
        (0.004, "+0.4%"),
        (0.5, "+50%"),
        (0.0004, "0%"),
    ],
)
def test_a_change_is_printed_as_a_percentage_with_a_true_minus_and_a_plus_for_a_rise(value, text):
    assert percent(value) == text


def test_an_axis_tick_has_no_plus_sign():
    assert tick_text(0.5) == "50%" and tick_text(-0.25) == f"{MINUS}25%"


def test_the_rows_are_ordered_best_first_and_the_best_is_on_top():
    figure = pw.change_bars(changes(), "model", "change", subject="proposed", backend="matplotlib")
    axes = figure.axes[0]
    labels = [text.get_text() for text in axes.get_yticklabels()]
    assert labels[0] == "Proposed" and labels[-1] == "Transformer"
    assert axes.get_yticks()[0] > axes.get_yticks()[-1]  # the first row is at the top


def test_a_bar_is_blue_for_the_subject_orange_when_worse_and_grey_otherwise():
    figure = pw.change_bars(changes(), "model", "change", subject="proposed", backend="matplotlib")
    palette = pw.preset("ocean").palette
    colours = [patch.get_facecolor() for patch in figure.axes[0].patches]
    from matplotlib.colors import to_rgba

    assert colours[0] == to_rgba(palette.subject)  # proposed, first in best-first order
    assert colours[-1] == to_rgba(palette.highlight)  # transformer, worse than the reference
    assert to_rgba(palette.grey_dark) in colours


def test_when_a_higher_value_is_better_a_rise_is_the_good_side():
    figure = pw.change_bars(changes(), "model", "change", lower_is_better=False, backend="matplotlib")
    labels = [text.get_text() for text in figure.axes[0].get_yticklabels()]
    assert labels[0] == "Transformer"
    palette = pw.preset("ocean").palette
    from matplotlib.colors import to_rgba

    assert figure.axes[0].patches[-1].get_facecolor() == to_rgba(palette.highlight)  # the fall of -0.38 is worse


def test_the_value_of_each_bar_is_printed_at_its_end():
    figure = pw.change_bars(changes(), "model", "change", subject="proposed", backend="matplotlib")
    printed = [text.get_text() for text in figure.axes[0].texts]
    assert f"{MINUS}38%" in printed and "+4%" in printed and "0%" in printed


def test_the_axis_is_left_out_and_the_reference_is_named_above_the_zero_line_by_default():
    figure = pw.change_bars(changes(), "model", "change", reference="persistence", backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_xlabel() == "" and len(axes.get_xticks()) == 0
    assert "Persistence" in [text.get_text() for text in axes.texts]
    assert any(float(segment[0][0]) == 0.0 for group in axes.collections for segment in group.get_segments())


def test_the_axis_can_be_asked_for_with_the_reference_in_its_title():
    figure = pw.change_bars(changes(), "model", "change", reference="persistence", axis=True, backend="matplotlib")
    axes = figure.axes[0]
    assert axes.get_xlabel() == "Change against persistence" and len(axes.get_xticks()) > 2
    assert "Persistence" not in [text.get_text() for text in axes.texts]


def test_a_side_without_a_bar_keeps_less_room_than_a_side_with_one():
    falls = pd.DataFrame({"model": ["a", "b"], "change": [-0.5, -0.2]})
    mixed = pd.DataFrame({"model": ["a", "b"], "change": [-0.5, 0.5]})
    only = pw.change_bars(falls, "model", "change", backend="matplotlib").axes[0].get_xlim()
    both = pw.change_bars(mixed, "model", "change", backend="matplotlib").axes[0].get_xlim()
    assert only[1] <= 0.2 and both[1] >= 0.5


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_change_chart_draws_on_every_engine(backend, tmp_path):
    figure = pw.change_bars(changes(), "model", "change", subject="proposed", backend=backend)
    assert pw.save(figure, tmp_path / "change.png").stat().st_size > 1000


def test_a_missing_column_and_an_unknown_subject_are_refused():
    with pytest.raises(MissingColumnError, match="'nope'"):
        pw.change_bars(changes(), "model", "nope", backend="matplotlib")
    with pytest.raises(ValueError, match="not a row"):
        pw.change_bars(changes(), "model", "change", subject="ghost", backend="matplotlib")


def test_a_frame_without_a_value_is_refused_with_a_message_not_an_axis_error():
    empty = pd.DataFrame({"model": ["a"], "change": [float("nan")]})
    with pytest.raises(ValueError, match="no value in 'change'"):
        pw.change_bars(empty, "model", "change", backend="matplotlib")
