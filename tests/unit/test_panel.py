import pandas as pd
import pytest

import pweza as pw
from pweza.charts.heatmap import cell_aspect
from pweza.errors import MissingColumnError, UnknownChoiceError
from pweza.sizes import TEXT_WIDTH, panel, type_scale
from pweza.style import BOOK_STYLE, DEFAULT_ASPECTS, THESIS_STYLE, preset


def first_tick_size(figure) -> float:
    return figure.axes[0].xaxis.get_ticklabels()[0].get_fontsize()


@pytest.mark.parametrize("aspect", [1.0, 1.5, 2.0, 3.0])
@pytest.mark.parametrize("size", ["column", "half", "slide", "phone", 0.4])
def test_the_plotting_area_has_the_aspect_asked_for_at_every_size(size, aspect):
    shape = panel(size, BOOK_STYLE, aspect=aspect, legend=True, title=True)
    assert shape.aspect == pytest.approx(aspect, rel=1e-3)
    assert 0 < shape.left + shape.right < 1 and 0 < shape.bottom + shape.top < 1


def test_a_fraction_of_the_text_width_sets_the_width():
    assert panel(0.4, BOOK_STYLE, aspect=2.0).width == pytest.approx(TEXT_WIDTH * 0.4, abs=0.01)


def test_a_legend_and_a_title_each_make_the_figure_taller_but_not_the_plot():
    plain = panel("half", BOOK_STYLE, aspect=2.0)
    with_legend = panel("half", BOOK_STYLE, aspect=2.0, legend=True)
    with_title = panel("half", BOOK_STYLE, aspect=2.0, title=True)
    assert with_legend.height > plain.height and with_title.height > plain.height
    assert with_legend.aspect == pytest.approx(plain.aspect)


def test_larger_type_needs_more_room_outside_the_plot():
    small = panel("half", BOOK_STYLE, aspect=2.0)
    large = panel("half", BOOK_STYLE.scaled(1.5), aspect=2.0)
    assert large.left * large.width > small.left * small.width
    assert large.height > small.height


def test_a_plot_height_replaces_the_aspect():
    shape = panel("column", BOOK_STYLE, aspect=2.0, plot_height=3.0)
    assert shape.height * (1 - shape.bottom - shape.top) == pytest.approx(3.0)


@pytest.mark.parametrize(
    ("size", "aspect", "plot_height", "message"),
    [
        (1.5, 2.0, None, "fraction"),
        (0.0, 2.0, None, "fraction"),
        ("half", 0.0, None, "must be positive"),
        ("half", 2.0, -1.0, "must be positive"),
    ],
)
def test_a_size_or_shape_that_cannot_be_drawn_is_refused(size, aspect, plot_height, message):
    with pytest.raises(ValueError, match=message):
        panel(size, BOOK_STYLE, aspect=aspect, plot_height=plot_height)


def test_an_unknown_size_name_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of"):
        panel("poster", BOOK_STYLE, aspect=2.0)


def test_type_is_set_at_the_printed_size_of_a_page_and_enlarged_for_a_slide():
    assert type_scale("column") == type_scale("half") == 1.0
    assert type_scale("slide") == pytest.approx(10.0 / TEXT_WIDTH, abs=0.01)
    assert type_scale("phone") > 1.0
    with pytest.raises(UnknownChoiceError):
        type_scale("poster")


def test_the_book_type_scale_is_eight_seven_and_nine_and_a_half_points():
    assert (BOOK_STYLE.label_size, BOOK_STYLE.note_size, BOOK_STYLE.title_size) == (8.0, 7.0, 9.5)


def test_scaling_a_style_changes_type_and_not_line_weights():
    larger = BOOK_STYLE.scaled(2.0)
    assert (larger.label_size, larger.note_size, larger.title_size) == (16.0, 14.0, 19.0)
    assert larger.subject_width == BOOK_STYLE.subject_width and larger.palette is BOOK_STYLE.palette
    with pytest.raises(ValueError, match="must be positive"):
        BOOK_STYLE.scaled(0.0)


def test_the_thesis_preset_has_larger_type_and_a_squarer_line_plot():
    assert preset("thesis") is THESIS_STYLE
    assert THESIS_STYLE.label_size == 10.0 and THESIS_STYLE.note_size == 8.0
    assert THESIS_STYLE.aspects["line"] < DEFAULT_ASPECTS["line"]


def test_an_aspect_can_be_changed_for_a_style_and_for_one_chart():
    frame = pd.DataFrame({"hour": range(10), "load": range(10)})
    squarer_style = BOOK_STYLE.modified(aspects={**DEFAULT_ASPECTS, "line": 1.2})
    default = pw.line(frame, "hour", "load", size="half", backend="matplotlib").get_size_inches()
    squarer = pw.line(frame, "hour", "load", size="half", backend="matplotlib", style=squarer_style).get_size_inches()
    single = pw.line(frame, "hour", "load", size="half", backend="matplotlib", aspect=1.2).get_size_inches()
    assert squarer[1] > default[1]
    assert tuple(single) == pytest.approx(tuple(squarer))


def test_a_style_with_an_aspect_that_is_not_positive_is_refused():
    with pytest.raises(ValueError, match="aspect of 'line'"):
        BOOK_STYLE.modified(aspects={"line": 0.0})


@pytest.mark.parametrize(("columns", "rows", "expected"), [(8, 4, 3.0), (2, 4, 1.0), (4, 4, 1.7), (3, 0, 3.0)])
def test_a_matrix_is_as_wide_as_its_cells_need_within_limits(columns, rows, expected):
    assert cell_aspect(columns, rows) == pytest.approx(expected)


def test_a_dumbbell_grows_with_its_rows():
    short = pd.DataFrame({"feeder": list("ab"), "before": [1, 2], "after": [2, 3]})
    long = pd.DataFrame({"feeder": list("abcdefghij"), "before": range(10), "after": range(1, 11)})
    heights = [
        pw.dumbbell(frame, "feeder", "before", "after", backend="matplotlib").get_size_inches()[1]
        for frame in (short, long)
    ]
    assert heights[1] > heights[0]


def test_type_on_a_phone_is_larger_than_on_a_page():
    frame = pd.DataFrame({"hour": range(10), "load": range(10)})
    page = first_tick_size(pw.line(frame, "hour", "load", size="half", backend="matplotlib"))
    phone = first_tick_size(pw.line(frame, "hour", "load", size="phone", backend="matplotlib"))
    assert phone == pytest.approx(page * 1.15)


@pytest.mark.parametrize("name", ["heatmap", "dumbbell"])
def test_a_missing_column_is_reported_by_name_before_the_height_is_computed(name):
    frame = pd.DataFrame({"a": ["x", "y"], "b": ["u", "v"], "v": [1, 2]})
    with pytest.raises(MissingColumnError, match="'nope'"):
        if name == "heatmap":
            pw.heatmap(frame, "nope", "b", "v", backend="matplotlib")
        else:
            pw.dumbbell(frame, "nope", "v", "v", backend="matplotlib")


def test_a_style_that_sets_only_some_aspects_keeps_the_family_default_for_the_rest():
    only_bars = BOOK_STYLE.modified(aspects={"bar": 1.0})
    assert only_bars.aspect_of("bar") == 1.0
    assert only_bars.aspect_of("line") == DEFAULT_ASPECTS["line"]
    frame = pd.DataFrame({"hour": range(5), "load": range(5)})
    assert pw.line(frame, "hour", "load", style=only_bars, backend="matplotlib") is not None


def test_a_kind_of_chart_that_does_not_exist_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of line, bar, strip, cloud"):
        BOOK_STYLE.aspect_of("pie")
