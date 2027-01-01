"""Tests of the style: presets, copies, sizes, the type scale and the aspects."""

import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnknownChoiceError
from pweza.style import DEFAULT_ASPECTS, STANDARD_STYLE, THESIS_STYLE, preset

pytestmark = pytest.mark.unit


def test_an_unknown_preset_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of standard, pweza"):
        pw.preset("neon")


def test_modified_returns_a_copy_and_leaves_the_preset_alone():
    larger = pw.preset("standard").modified(base_size=14)
    assert (larger.base_size, pw.preset("standard").base_size) == (14, 10.0)


@pytest.mark.parametrize("field", ["base_size", "title_size", "line_width", "point_size"])
def test_a_non_positive_size_is_rejected(field):
    with pytest.raises(ValueError, match=f"{field} must be positive"):
        pw.preset("standard").modified(**{field: 0})


def test_modified_rejects_a_name_that_is_not_a_field():
    with pytest.raises(TypeError):
        pw.preset("standard").modified(colour="red")


def test_a_style_names_the_line_weights_of_the_book_and_rejects_a_non_positive_one():
    assert (
        pw.preset("standard").subject_width,
        pw.preset("standard").second_width,
        pw.preset("standard").context_width,
    ) == (
        1.7,
        0.85,
        0.5,
    )
    standard = pw.preset("standard")
    assert standard.subject_width > standard.second_width > standard.context_width
    with pytest.raises(ValueError, match="second_width"):
        pw.preset("standard").modified(second_width=0)


def test_the_book_type_scale_is_eight_seven_and_nine_and_a_half_points():
    assert (STANDARD_STYLE.label_size, STANDARD_STYLE.note_size, STANDARD_STYLE.title_size) == (8.0, 7.0, 9.5)


def test_scaling_a_style_changes_type_and_not_line_weights():
    larger = STANDARD_STYLE.scaled(2.0)
    assert (larger.label_size, larger.note_size, larger.title_size) == (16.0, 14.0, 19.0)
    assert larger.subject_width == STANDARD_STYLE.subject_width and larger.palette is STANDARD_STYLE.palette
    with pytest.raises(ValueError, match="must be positive"):
        STANDARD_STYLE.scaled(0.0)


def test_the_thesis_preset_has_larger_type_and_a_squarer_line_plot():
    assert preset("thesis") is THESIS_STYLE
    assert THESIS_STYLE.label_size == 10.0 and THESIS_STYLE.note_size == 8.0
    assert THESIS_STYLE.aspects["line"] < DEFAULT_ASPECTS["line"]


def test_a_style_with_an_aspect_that_is_not_positive_is_refused():
    with pytest.raises(ValueError, match="aspect of 'line'"):
        STANDARD_STYLE.modified(aspects={"line": 0.0})


def test_a_style_that_sets_only_some_aspects_keeps_the_family_default_for_the_rest():
    only_bars = STANDARD_STYLE.modified(aspects={"bar": 1.0})
    assert only_bars.aspect_of("bar") == 1.0
    assert only_bars.aspect_of("line") == DEFAULT_ASPECTS["line"]
    frame = pd.DataFrame({"hour": range(5), "load": range(5)})
    assert pw.line(frame, "hour", "load", style=only_bars, backend="matplotlib") is not None


def test_a_kind_of_chart_that_does_not_exist_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of line, bar, strip, cloud"):
        STANDARD_STYLE.aspect_of("pie")
