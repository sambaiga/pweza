"""Tests of direct labels: their placement, the room they need, and their use on the line chart."""

from itertools import pairwise

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import AxisLimits
from pweza.charts.endlabels import end_labels, label_gap, plan_end_labels, right_edge, room_share, separate
from pweza.charts.preparation import prepare
from pweza.errors import UnsupportedFeatureError

pytestmark = pytest.mark.unit

BACKENDS = ["matplotlib", "letsplot", "plotnine"]
OCEAN = pw.preset("ocean").palette


@pytest.fixture
def series() -> pd.DataFrame:
    hours = np.arange(10)
    frames = [
        pd.DataFrame({"hour": hours, "load": 30.0 + hours, "series": "forecast"}),
        pd.DataFrame({"hour": hours, "load": 30.5 + hours, "series": "observed"}),
        pd.DataFrame({"hour": hours, "load": 60.0 + hours, "series": "baseline"}),
    ]
    return pd.concat(frames, ignore_index=True)


def test_values_that_are_far_apart_stay_where_they_are():
    assert separate([1.0, 10.0, 20.0], 2.0) == [1.0, 10.0, 20.0]


def test_values_that_overlap_are_pushed_apart_about_their_mean():
    moved = separate([10.0, 10.2, 30.0], 1.0)
    assert moved == pytest.approx([9.6, 10.6, 30.0])
    assert np.mean(moved[:2]) == pytest.approx(10.1)


def test_the_order_and_the_positions_of_unsorted_values_are_kept():
    moved = separate([30.0, 10.0, 10.2], 1.0)
    assert moved[0] == 30.0 and moved[1] < moved[2]
    assert moved[2] - moved[1] == pytest.approx(1.0)


@pytest.mark.parametrize("values", [[], [4.0]])
def test_fewer_than_two_values_are_returned_unchanged(values):
    assert separate(values, 5.0) == values


def test_a_negative_gap_is_refused():
    with pytest.raises(ValueError, match="must not be negative"):
        separate([1.0, 2.0], -1.0)


def test_the_label_of_each_series_is_at_its_last_point_in_its_own_readable_colour(series):
    colours = list(OCEAN.series[:3])
    labels = end_labels(series, "hour", "load", "series", ["forecast", "observed", "baseline"], colours, OCEAN, 0.1)
    assert [label.text for label in labels] == ["Forecast", "Observed", "Baseline"]
    assert [label.x for label in labels] == [9, 9, 9]
    assert [label.y for label in labels] == pytest.approx([39.0, 39.5, 69.0])
    assert labels[1].colour == OCEAN.readable(colours[1])


def test_a_series_with_no_value_has_no_label_and_a_missing_last_value_uses_the_last_known(series):
    series.loc[(series["series"] == "forecast") & (series["hour"] == 9), "load"] = np.nan
    without = series[series["series"] != "baseline"]
    labels = end_labels(
        without, "hour", "load", "series", ["forecast", "observed", "baseline"], ["#000000"] * 3, OCEAN, 0.1
    )
    assert [label.text for label in labels] == ["Forecast", "Observed"]
    assert labels[0].x == 8


def test_labels_that_would_touch_are_separated_by_the_gap(series):
    labels = end_labels(
        series, "hour", "load", "series", ["forecast", "observed", "baseline"], ["#000000"] * 3, OCEAN, 2.0
    )
    assert labels[1].y - labels[0].y == pytest.approx(2.0)


def test_the_gap_is_a_line_and_a_third_of_the_text_in_data_units():
    assert label_gap(100.0, 100.0, 10.0) == pytest.approx(13.0)


def test_room_grows_with_the_longest_label_and_is_capped():
    assert room_share(["Forecast"], 200.0, 8.0) < room_share(["Forecast", "Persistence"], 200.0, 8.0)
    assert room_share(["A very long series name indeed"], 100.0, 8.0) == 0.45
    assert room_share([], 200.0, 8.0) == pytest.approx(3.0 / 200.0)


def test_the_right_edge_leaves_the_labels_their_share_of_the_widened_axis():
    frame = pd.DataFrame({"hour": [0, 10]})
    assert right_edge(frame, "hour", 0.2) == pytest.approx(12.5)


def test_the_right_edge_of_dates_is_a_date():
    frame = pd.DataFrame({"day": pd.to_datetime(["2026-01-01", "2026-01-11"])})
    assert right_edge(frame, "day", 0.5) == pd.Timestamp("2026-01-21")


def plan_for(frame: pd.DataFrame, horizontal: str = "hour"):
    setup = prepare(
        frame,
        {"horizontal": horizontal},
        title=None,
        xlabel=None,
        ylabel=None,
        default_horizontal="x",
        default_vertical="y",
        size="half",
        backend="matplotlib",
        style=None,
    )
    names = ["forecast", "observed", "baseline"]
    return plan_end_labels(
        setup, frame, horizontal, "load", "series", names, ["#000000"] * 3, AxisLimits(30.0, 70.0, (30.0, 50.0, 70.0))
    )


def test_a_plan_widens_the_limits_when_a_label_had_to_move_outside_them(series):
    series.loc[series["series"] == "baseline", "load"] = 30.0
    plan = plan_for(series)
    assert plan.limits.bottom <= min(label.y for label in plan.labels)
    assert plan.limits.top >= max(label.y for label in plan.labels)


def test_a_plan_keeps_ticks_inside_the_data_for_a_numeric_axis_and_none_for_dates(series):
    plan = plan_for(series)
    assert plan.ticks and all(0 <= tick <= 9 for tick in plan.ticks)
    dated = series.assign(hour=pd.Timestamp("2026-01-01") + pd.to_timedelta(series["hour"], unit="D"))
    assert plan_for(dated).ticks == ()


@pytest.mark.parametrize("backend", BACKENDS)
def test_every_engine_draws_direct_labels_and_saves_them(series, backend, tmp_path):
    figure = pw.line(series, "hour", "load", by="series", label_ends=True, legend=False, backend=backend)
    assert pw.save(figure, tmp_path / "labels.png").stat().st_size > 2000
    plt.close("all")


def test_matplotlib_names_each_line_in_readable_ink_and_extends_the_axis(series):
    figure = pw.line(series, "hour", "load", by="series", label_ends=True, legend=False, backend="matplotlib")
    axes = figure.axes[0]
    texts = {text.get_text(): text for text in axes.texts}
    assert set(texts) == {"Forecast", "Observed", "Baseline"}
    assert texts["Forecast"].get_color() == OCEAN.readable(OCEAN.subject)
    assert axes.get_xlim()[1] > 9
    assert all(tick <= 9 for tick in axes.get_xticks())


def test_the_legend_can_be_dropped_and_is_kept_by_default(series):
    dropped = pw.line(series, "hour", "load", by="series", label_ends=True, legend=False, backend="matplotlib")
    kept = pw.line(series, "hour", "load", by="series", label_ends=True, backend="matplotlib")
    assert dropped.axes[0].get_legend() is None and kept.axes[0].get_legend() is not None


def test_direct_labels_need_a_grouping_column(series):
    with pytest.raises(UnsupportedFeatureError, match="give by"):
        pw.line(series, "hour", "load", label_ends=True, backend="matplotlib")


def test_direct_labels_work_on_a_date_axis(series):
    dated = series.assign(hour=pd.Timestamp("2026-01-01") + pd.to_timedelta(series["hour"], unit="D"))
    figure = pw.line(dated, "hour", "load", by="series", label_ends=True, legend=False, backend="matplotlib")
    assert len(figure.axes[0].texts) == 3


def test_labels_that_are_close_do_not_overlap_on_the_page(series):
    figure = pw.line(series, "hour", "load", by="series", label_ends=True, legend=False, backend="matplotlib")
    figure.canvas.draw()
    boxes = sorted((text.get_window_extent() for text in figure.axes[0].texts), key=lambda box: box.y0)
    assert all(lower.y1 <= upper.y0 + 1 for lower, upper in pairwise(boxes))


def test_end_labels_on_a_text_horizontal_axis_are_refused_with_a_way_out():
    frame = pd.DataFrame(
        {"day": ["Mon", "Tue"] * 2, "mean": [1.0, 2.0, 2.0, 3.0], "season": ["Dry", "Dry", "Wet", "Wet"]}
    )
    with pytest.raises(UnsupportedFeatureError, match="numeric or datetime"):
        pw.line(frame, "day", "mean", by="season", label_ends=True, legend=False)
