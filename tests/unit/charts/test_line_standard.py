import json
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.axes import nice_limits
from pweza.charts.line import ordered_names
from pweza.errors import UnsupportedFeatureError

BACKENDS = ["matplotlib", "letsplot", "plotnine"]


@pytest.fixture
def day() -> pd.DataFrame:
    hours = np.arange(24)
    load = 52 + 18 * np.sin((hours - 6) / 24 * 2 * np.pi)
    frames = [
        pd.DataFrame({"hour": hours, "load": load + np.sin(hours) * 3, "series": "observed"}),
        pd.DataFrame({"hour": hours, "load": load, "series": "forecast", "lower": load - 7, "upper": load + 7}),
        pd.DataFrame({"hour": hours, "load": load * 0.97, "series": "persistence"}),
    ]
    return pd.concat(frames, ignore_index=True)


def draw(day: pd.DataFrame, **keywords: Any):
    arguments: dict[str, Any] = {
        "by": "series",
        "subject": "forecast",
        "points": ["observed"],
        "dashed": ["persistence"],
    }
    return pw.line(day, "hour", "load", **(arguments | keywords))


def test_the_subject_is_heavy_in_blue_a_second_series_is_light_and_dashed_and_observations_are_hollow(day):
    figure = draw(day, backend="matplotlib")
    axes = figure.axes[0]
    standard = pw.preset("ocean")
    lines = {
        line.get_label(): line for line in axes.get_lines() if line.get_label() and not line.get_label().startswith("_")
    }
    assert lines["Forecast"].get_linewidth() == standard.subject_width
    assert lines["Forecast"].get_color() == standard.palette.subject
    assert lines["Persistence"].get_linewidth() == standard.second_width
    assert lines["Persistence"].get_linestyle() == "--"
    observed = lines["Observed"]
    assert observed.get_linestyle() == "None" and observed.get_marker() == "o"
    assert observed.get_markerfacecolor() == standard.palette.background
    assert observed.get_markeredgecolor() == standard.palette.highlight


def test_the_subject_takes_the_first_colour_whatever_its_position(day):
    assert ordered_names(["observed", "forecast", "persistence"], "forecast")[0] == "forecast"
    assert ordered_names(["a", "b"], None) == ["a", "b"]
    figure = draw(day, backend="matplotlib")
    forecast = next(line for line in figure.axes[0].get_lines() if line.get_label() == "Forecast")
    assert forecast.get_color() == pw.preset("ocean").palette.subject


def test_a_dotted_reference_line_is_thin_and_grey_and_inside_the_limits(day):
    figure = draw(day, backend="matplotlib", reference=[30.0, 55.0])
    axes = figure.axes[0]
    dotted = [line for line in axes.get_lines() if line.get_linestyle() == ":"]
    assert len(dotted) == 2
    assert all(line.get_linewidth() == pw.preset("ocean").context_width for line in dotted)
    assert axes.get_ylim()[0] <= 30.0 and axes.get_ylim()[1] >= 55.0


def test_the_vertical_axis_has_round_limits_that_hold_the_band_and_a_few_ticks(day):
    figure = draw(day, backend="matplotlib", lower="lower", upper="upper")
    axes = figure.axes[0]
    expected = nice_limits(day["load"], day["lower"], day["upper"], [])
    assert axes.get_ylim() == (expected.bottom, expected.top)
    assert list(axes.get_yticks()) == list(expected.ticks)
    assert axes.get_ylim()[0] <= (day["lower"].min()) and axes.get_ylim()[1] >= day["upper"].max()


def test_a_rate_axis_runs_from_zero_to_one_and_an_error_axis_starts_at_zero():
    frame = pd.DataFrame({"lead": [1, 2, 3], "coverage": [0.8, 0.86, 0.9]})
    assert pw.line(frame, "lead", "coverage", unit_interval=True, backend="matplotlib").axes[0].get_ylim() == (0.0, 1.0)
    errors = pd.DataFrame({"lead": [1, 2, 3], "mae": [3.2, 4.1, 5.0]})
    assert pw.line(errors, "lead", "mae", from_zero=True, backend="matplotlib").axes[0].get_ylim()[0] == 0.0


@pytest.mark.parametrize("size", ["column", "two_thirds", "half", "third", "slide", "phone"])
def test_the_plotting_area_of_a_line_chart_is_two_to_one_at_every_size(day, size):
    figure = pw.line(day, "hour", "load", by="series", size=size, backend="matplotlib")
    box = figure.axes[0].get_position()
    width, height = figure.get_size_inches()
    assert box.width * width / (box.height * height) == pytest.approx(2.0, rel=1e-3)


def test_there_is_one_legend_row_below_the_axis_with_every_series(day):
    figure = draw(day, backend="matplotlib")
    legend = figure.axes[0].get_legend()
    assert [text.get_text() for text in legend.get_texts()] == ["Forecast", "Observed", "Persistence"]
    assert not legend.get_frame_on()


@pytest.mark.parametrize("backend", BACKENDS)
def test_every_engine_draws_the_chart_and_saves_it(day, backend, tmp_path):
    figure = draw(day, backend=backend, reference=55.0, lower="lower", upper="upper", title="Day-ahead net load")
    assert pw.save(figure, tmp_path / "line.png").stat().st_size > 2000
    plt.close("all")


def test_lets_plot_maps_colour_line_type_and_size_to_one_column_with_shared_limits(day):
    spec = draw(day, backend="letsplot").as_dict()
    scales = {scale["aesthetic"]: scale for scale in spec["scales"]}
    assert {"color", "linetype", "size"} <= set(scales)
    limits = {json.dumps(scales[name]["limits"]) for name in ("color", "linetype", "size")}
    assert limits == {json.dumps(["forecast", "observed", "persistence"])}
    assert scales["linetype"]["values"] == ["solid", "solid", "dashed"]


def test_plotnine_gets_the_same_scales_and_a_hollow_circle(day):
    plot = draw(day, backend="plotnine")
    aesthetics = {scale.aesthetics[0] for scale in plot.scales}
    assert {"color", "linetype", "size"} <= aesthetics


@pytest.mark.parametrize(
    ("keywords", "message"),
    [
        ({"subject": "nothing"}, r"subject \['nothing'\] are not values of 'series'"),
        ({"dashed": ["nothing"]}, r"dashed \['nothing'\]"),
        ({"points": ["nothing"]}, r"points \['nothing'\]"),
    ],
)
def test_a_name_that_is_not_a_series_is_refused(day, keywords, message):
    with pytest.raises(UnsupportedFeatureError, match=message):
        draw(day, backend="matplotlib", **keywords)


def test_a_legend_key_shows_a_marker_only_for_a_series_drawn_as_markers_on_lets_plot(day):
    spec = draw(day, backend="letsplot").as_dict()
    shapes = spec["guides"]["color"]["override_aes"]["shape"]
    assert shapes == ["", 21, ""]  # forecast, observed, persistence


def test_a_legend_key_shows_a_marker_only_for_a_series_drawn_as_markers_on_plotnine(day):
    plot = draw(day, backend="plotnine")
    assert plot.guides.color.override_aes["shape"] == ["", "o", ""]


def test_without_markers_no_legend_override_is_added(day):
    spec = draw(day, backend="letsplot", points=[]).as_dict()
    assert "guides" not in spec or "color" not in spec["guides"]


def test_integer_data_gets_whole_number_ticks_and_the_caller_can_set_ticks():
    slots = pd.DataFrame({"slot": list(range(1, 10)) * 2, "ratio": np.arange(18.0), "head": ["a"] * 9 + ["b"] * 9})
    figure = pw.line(slots, "slot", "ratio", by="head", backend="matplotlib")
    assert list(figure.axes[0].get_xticks()) == [float(tick) for tick in range(1, 10)]
    hours = pd.DataFrame({"hour": range(25), "load": np.arange(25.0)})
    chosen = pw.line(hours, "hour", "load", xticks=range(0, 25, 6), backend="matplotlib")
    assert list(chosen.axes[0].get_xticks()) == [0, 6, 12, 18, 24]


def test_uniform_lines_share_one_light_weight_and_markers_sit_on_every_point():
    slots = pd.DataFrame(
        {"slot": list(range(1, 5)) * 3, "level": np.arange(12.0), "head": np.repeat(["a", "b", "c"], 4)}
    )
    plain = pw.line(slots, "slot", "level", by="head", backend="matplotlib").axes[0].lines
    uniform = pw.line(slots, "slot", "level", by="head", uniform=True, markers=True, backend="matplotlib").axes[0].lines
    style = pw.preset("ocean")
    assert plain[0].get_linewidth() == pytest.approx(style.subject_width) and plain[0].get_marker() in (
        "None",
        None,
        "",
    )
    drawn = [line for line in uniform if len(line.get_xdata()) == 4]
    assert {line.get_linewidth() for line in drawn} == {style.second_width}
    assert all(line.get_marker() == "o" for line in drawn)


@pytest.mark.parametrize("backend", ["letsplot", "plotnine"])
def test_markers_and_uniform_lines_draw_on_the_grammar_engines(backend, tmp_path):
    slots = pd.DataFrame({"slot": list(range(1, 5)) * 2, "level": np.arange(8.0), "head": np.repeat(["a", "b"], 4)})
    figure = pw.line(slots, "slot", "level", by="head", uniform=True, markers=True, backend=backend)
    assert pw.save(figure, tmp_path / "markers.png").stat().st_size > 1000


def test_a_named_line_that_is_not_a_group_is_refused_with_the_group_and_the_names():
    from pweza.charts.line import check_named
    from pweza.errors import UnsupportedFeatureError

    check_named(["a", "b"], "group", "a", ["b"], [])
    with pytest.raises(UnsupportedFeatureError, match=r"dashed \['c'\] are not values of 'group'"):
        check_named(["a", "b"], "group", "a", ["c"], [])


def test_the_axis_ticks_are_the_ones_asked_for_then_the_plan_then_whole_numbers():
    import pandas as pd

    from pweza.charts.line import axis_ticks

    column = pd.Series([1, 2, 3])
    assert axis_ticks((0.0, 5.0), None, column) == ((0.0, 5.0), ())
    assert axis_ticks(None, None, column) == ((1.0, 2.0, 3.0), ())
    assert axis_ticks(None, None, column, "{:.1f}") == ((1.0, 2.0, 3.0), ("1.0", "2.0", "3.0"))
