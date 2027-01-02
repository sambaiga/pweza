"""Tests that every chart renders on every engine, returns the engine's own object and keeps the family's rules."""

import matplotlib.figure
import pytest

import pweza as pw
from pweza.errors import MissingColumnError, UnknownChoiceError, UnsupportedFeatureError

pytestmark = pytest.mark.integration


def draw_each(backend, day, scores, skill, feeders, folds):
    return {
        "line": pw.line(day, "hour", "load", by="series", lower="lower", upper="upper", backend=backend),
        "bar": pw.bar(scores, "model", "nrmse", by="feeder", backend=backend),
        "heatmap": pw.heatmap(skill, "horizon", "model", "skill", backend=backend),
        "dumbbell": pw.dumbbell(feeders, "feeder", "persistence", "twiga", backend=backend),
        "strip": pw.strip(folds, "model", "error", backend=backend),
    }


def test_every_chart_renders_to_a_png_on_every_engine(backend, day, scores, skill, feeders, folds, tmp_path):
    for name, figure in draw_each(backend, day, scores, skill, feeders, folds).items():
        path = pw.save(figure, tmp_path / f"{name}-{backend}.png")
        assert path.stat().st_size > 2000, name


def test_the_figure_is_the_engines_own_object(day):
    assert isinstance(pw.line(day, "hour", "load", backend="matplotlib"), matplotlib.figure.Figure)
    assert type(pw.line(day, "hour", "load", backend="plotnine")).__module__.startswith("plotnine")
    assert type(pw.line(day, "hour", "load", backend="letsplot")).__module__.startswith("lets_plot")


def test_the_current_engine_is_used_when_none_is_given(day):
    with pw.using(backend="matplotlib"):
        assert isinstance(pw.line(day, "hour", "load"), matplotlib.figure.Figure)


def test_a_missing_column_names_the_columns_the_frame_has(day):
    with pytest.raises(MissingColumnError, match="horizontal column 'time' is not in the frame; its columns are hour"):
        pw.line(day, "time", "load")


def test_a_band_needs_both_edges(day):
    with pytest.raises(UnsupportedFeatureError, match="both lower and upper"):
        pw.line(day, "hour", "load", lower="lower")


def test_an_unknown_engine_or_size_is_refused_with_the_valid_names(day):
    with pytest.raises(UnknownChoiceError, match="choose one of letsplot, plotnine, matplotlib"):
        pw.line(day, "hour", "load", backend="bokeh")
    with pytest.raises(UnknownChoiceError, match="choose one of column, two_thirds, half, third, slide, phone"):
        pw.line(day, "hour", "load", size="poster", backend="matplotlib")


def test_a_fifth_category_is_refused_with_advice(day):
    many = day.assign(series=[f"s{index % 5}" for index in range(len(day))])
    with pytest.raises(ValueError, match="group the rest"):
        pw.line(many, "hour", "load", by="series", backend="matplotlib")


def test_matplotlib_titles_and_the_default_axis_names(day):
    figure = pw.line(day, "hour", "load", title="Load", backend="matplotlib")
    axes = figure.axes[0]
    assert (axes.get_title(loc="left"), axes.get_xlabel(), axes.get_ylabel()) == ("Load", "Hour", "Load")


def test_an_empty_axis_title_is_hidden_on_matplotlib(day):
    axes = pw.line(day, "hour", "load", xlabel="", backend="matplotlib").axes[0]
    assert axes.get_xlabel() == ""


def test_matplotlib_lines_use_the_palette_series_in_order_of_first_appearance(day):
    axes = pw.line(day, "hour", "load", by="series", backend="matplotlib").axes[0]
    from matplotlib.colors import to_hex

    colours = [to_hex(line.get_color()).upper() for line in axes.get_lines()]
    assert colours == list(pw.OCEAN.categories(2))
    assert [text.get_text() for text in axes.get_legend().get_texts()] == ["Observed", "Forecast"]


def test_a_custom_style_changes_the_colours(day):
    figure = pw.line(day, "hour", "load", backend="matplotlib", style="pweza")
    from matplotlib.colors import to_hex

    assert to_hex(figure.axes[0].get_lines()[0].get_color()).upper() == pw.PWEZA.subject


def test_the_strip_chart_is_identical_on_every_run(folds):
    first = pw.strip(folds, "model", "error", backend="matplotlib").axes[0].collections[0].get_offsets()
    second = pw.strip(folds, "model", "error", backend="matplotlib").axes[0].collections[0].get_offsets()
    assert (first == second).all()


def test_the_heatmap_prints_every_value_and_can_print_none(skill):
    with_numbers = pw.heatmap(skill, "horizon", "model", "skill", backend="matplotlib").axes[0]
    without = pw.heatmap(skill, "horizon", "model", "skill", decimals=None, backend="matplotlib").axes[0]
    assert (len(with_numbers.texts), len(without.texts)) == (6, 0)


def test_the_dumbbell_lists_the_first_row_on_top(feeders):
    axes = pw.dumbbell(feeders, "feeder", "persistence", "twiga", backend="matplotlib").axes[0]
    labels = [text.get_text() for text in axes.get_yticklabels()]
    positions = list(axes.get_yticks())
    assert labels[positions.index(max(positions))] == "A"


def test_the_band_is_drawn_only_from_rows_that_have_an_interval(day):
    partial = day.assign(
        lower=day["lower"].where(day["series"] == "forecast"), upper=day["upper"].where(day["series"] == "forecast")
    )
    spec = pw.line(partial, "hour", "load", by="series", lower="lower", upper="upper", backend="letsplot").as_dict()
    ribbon = next(layer for layer in spec["layers"] if layer["geom"] == "ribbon")
    assert len(ribbon["data"]["lower"]) == 24


def test_error_bars_sit_on_each_bar_and_need_both_ends(scores):
    spread = scores.assign(low=scores["nrmse"] - 0.01, high=scores["nrmse"] + 0.02)
    figure = pw.bar(spread, "model", "nrmse", by="feeder", lower="low", upper="high", backend="matplotlib")
    whiskers = [
        collection for collection in figure.axes[0].collections if len(collection.get_segments()) == len(spread) // 2
    ]
    assert len(whiskers) == 2  # one set of error bars for each group
    assert len(figure.axes[0].containers) >= 2
    with pytest.raises(UnsupportedFeatureError, match="both lower and upper"):
        pw.bar(spread, "model", "nrmse", lower="low", backend="matplotlib")


@pytest.mark.parametrize("engine", ["letsplot", "plotnine"])
def test_error_bars_draw_on_the_grammar_engines(engine, scores, tmp_path):
    spread = scores.assign(low=scores["nrmse"] - 0.01, high=scores["nrmse"] + 0.02)
    figure = pw.bar(spread, "model", "nrmse", by="feeder", lower="low", upper="high", backend=engine)
    assert pw.save(figure, tmp_path / "bars.png").stat().st_size > 2000


@pytest.mark.parametrize("backend", ["letsplot", "plotnine", "matplotlib"])
def test_the_strip_draws_clouds_and_boxes_on_every_engine(folds, backend):
    assert pw.strip(folds, "model", "error", clouds=True, boxes=True, backend=backend) is not None


def test_the_clouds_move_the_dots_to_the_right_of_their_category(folds):
    figure = pw.strip(folds, "model", "error", clouds=True, backend="matplotlib")
    offsets = figure.axes[0].collections[0].get_offsets()
    beside = offsets[:, 0] % 1
    assert ((beside >= 0.1 - 1e-9) & (beside <= 0.32 + 1e-9)).all()


def test_without_clouds_the_dots_scatter_on_both_sides_of_their_category(folds):
    figure = pw.strip(folds, "model", "error", backend="matplotlib")
    beside = figure.axes[0].collections[0].get_offsets()[:, 0] % 1
    assert (beside > 0.5).any() and (beside < 0.5).any()
