"""Tests of the style: presets, copies, sizes, the type scale and the aspects."""

import pandas as pd
import pytest

import pweza as pw
from pweza.errors import UnknownChoiceError
from pweza.style import DEFAULT_ASPECTS, JOURNAL_STYLE, OCEAN_STYLE, preset

pytestmark = pytest.mark.unit


def test_an_unknown_preset_lists_the_valid_ones():
    with pytest.raises(UnknownChoiceError, match="choose one of ocean, night, pweza, journal"):
        pw.preset("neon")


def test_modified_returns_a_copy_and_leaves_the_preset_alone():
    larger = pw.preset("ocean").modified(base_size=14)
    assert (larger.base_size, pw.preset("ocean").base_size) == (14, 10.0)


@pytest.mark.parametrize("field", ["base_size", "title_size", "line_width", "point_size"])
def test_a_non_positive_size_is_rejected(field):
    with pytest.raises(ValueError, match=f"{field} must be positive"):
        pw.preset("ocean").modified(**{field: 0})


def test_modified_rejects_a_name_that_is_not_a_field():
    with pytest.raises(TypeError):
        pw.preset("ocean").modified(colour="red")


def test_a_style_names_the_line_weights_of_the_book_and_rejects_a_non_positive_one():
    assert (
        pw.preset("ocean").subject_width,
        pw.preset("ocean").second_width,
        pw.preset("ocean").context_width,
    ) == (
        1.7,
        0.85,
        0.5,
    )
    standard = pw.preset("ocean")
    assert standard.subject_width > standard.second_width > standard.context_width
    with pytest.raises(ValueError, match="second_width"):
        pw.preset("ocean").modified(second_width=0)


def test_the_book_type_scale_is_eight_seven_and_nine_and_a_half_points():
    assert (OCEAN_STYLE.label_size, OCEAN_STYLE.note_size, OCEAN_STYLE.title_size) == (8.0, 7.0, 9.5)


def test_scaling_a_style_changes_type_and_not_line_weights():
    larger = OCEAN_STYLE.scaled(2.0)
    assert (larger.label_size, larger.note_size, larger.title_size) == (16.0, 14.0, 19.0)
    assert larger.subject_width == OCEAN_STYLE.subject_width and larger.palette is OCEAN_STYLE.palette
    with pytest.raises(ValueError, match="must be positive"):
        OCEAN_STYLE.scaled(0.0)


def test_the_journal_preset_has_larger_type_and_a_squarer_line_plot():
    assert preset("journal") is JOURNAL_STYLE
    assert JOURNAL_STYLE.label_size == 10.0 and JOURNAL_STYLE.note_size == 8.0
    assert JOURNAL_STYLE.aspects["line"] < DEFAULT_ASPECTS["line"]


def test_a_style_with_an_aspect_that_is_not_positive_is_refused():
    with pytest.raises(ValueError, match="aspect of 'line'"):
        OCEAN_STYLE.modified(aspects={"line": 0.0})


def test_a_style_that_sets_only_some_aspects_keeps_the_family_default_for_the_rest():
    only_bars = OCEAN_STYLE.modified(aspects={"bar": 1.0})
    assert only_bars.aspect_of("bar") == 1.0
    assert only_bars.aspect_of("line") == DEFAULT_ASPECTS["line"]
    frame = pd.DataFrame({"hour": range(5), "load": range(5)})
    assert pw.line(frame, "hour", "load", style=only_bars, backend="matplotlib") is not None


def test_a_kind_of_chart_that_does_not_exist_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of line, bar, strip, cloud"):
        OCEAN_STYLE.aspect_of("pie")


def test_the_lagoon_preset_is_serif_print_type_in_the_teal_palette_with_a_squarer_line_plot():
    lagoon = preset("lagoon")
    assert lagoon.palette.subject == "#107591"
    assert lagoon.font == "Times New Roman" and lagoon.label_size == 10.0
    assert lagoon.aspect_of("line") == 1.4 and lagoon.aspect_of("bar") == 1.6


def test_the_web_preset_keeps_the_ocean_colours_and_draws_every_kind_of_chart_at_the_golden_ratio():
    web = preset("web")
    assert web.palette == preset("ocean").palette
    assert web.font == "Inter"
    assert {web.aspect_of(kind) for kind in ("line", "bar", "strip", "cloud")} == {1.618}
