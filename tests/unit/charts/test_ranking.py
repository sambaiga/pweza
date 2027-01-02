"""Tests of the ranking chart."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.ranking import value_limits

pytestmark = pytest.mark.unit

TABLE = pd.DataFrame({"feature": ["a", "b", "c", "d"], "score": [3.0, 9.0, 1.0, 5.0]})


def rgba(colour):
    return (*(int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)), 1.0)


def test_the_largest_value_is_on_top_and_each_value_is_written():
    axes = pw.ranking(TABLE, "feature", "score", backend="matplotlib").axes[0]
    assert [label.get_text() for label in axes.get_yticklabels()] == ["B", "D", "A", "C"]
    assert [text.get_text() for text in axes.texts] == ["9.0", "5.0", "3.0", "1.0"]


def test_without_sorting_the_rows_keep_their_order():
    axes = pw.ranking(TABLE, "feature", "score", sort=False, backend="matplotlib").axes[0]
    assert [label.get_text() for label in axes.get_yticklabels()] == ["A", "B", "C", "D"]


def test_the_written_values_share_one_column_and_a_negative_one_has_a_true_minus():
    frame = TABLE.assign(score=[3.0, -2.0, 1.0, 5.0])
    axes = pw.ranking(frame, "feature", "score", backend="matplotlib").axes[0]
    written = {text.get_text(): text.get_position()[0] for text in axes.texts}
    assert "\u22122.0" in written
    assert len(set(written.values())) == 1


def test_every_bar_sits_on_a_track_that_runs_the_length_of_the_axis():
    axes = pw.ranking(TABLE, "feature", "score", backend="matplotlib").axes[0]
    track, bars = axes.collections[0], axes.collections[1]
    left, right = axes.get_xlim()
    assert len(track.get_segments()) == len(bars.get_segments()) == 4
    assert track.get_segments()[0][0][0] == left
    assert track.get_segments()[0][1][0] < right


def test_highlighted_rows_are_in_the_subject_colour_and_the_others_in_the_supporting_colour():
    figure = pw.ranking(TABLE, "feature", "score", highlight=["b"], backend="matplotlib")
    palette = pw.current_style().palette
    colours = figure.axes[0].collections[1].get_colors()
    assert tuple(colours[0]) == pytest.approx(rgba(palette.subject), abs=0.01)
    assert tuple(colours[1]) == pytest.approx(rgba(palette.support), abs=0.01)


def test_the_limits_leave_room_at_the_right_for_the_written_values():
    limits = value_limits(np.array([9.0, 1.0]), 0.0)
    assert limits[1] > 9.0 * 1.15


def test_every_engine_draws_the_ranking(backend):
    assert pw.ranking(TABLE, "feature", "score", highlight=["b"], backend=backend) is not None


def test_a_highlight_that_is_not_a_category_is_refused():
    with pytest.raises(ValueError, match="not categories"):
        pw.ranking(TABLE, "feature", "score", highlight=["zzz"])
