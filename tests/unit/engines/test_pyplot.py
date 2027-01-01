"""Tests of the matplotlib engine: rc parameters, figures that stay out of pyplot, legend and titles."""

import matplotlib.pyplot as plt
import pytest

from pweza.engines import pyplot
from pweza.engines.grammar import Titles
from pweza.sizes import panel
from pweza.style import PWEZA_STYLE, STANDARD_STYLE

pytestmark = pytest.mark.unit


def test_the_rc_parameters_set_the_book_type_scale_and_no_grid():
    rc = pyplot.rc_parameters(STANDARD_STYLE)
    assert rc["axes.labelsize"] == rc["xtick.labelsize"] == STANDARD_STYLE.label_size
    assert rc["legend.fontsize"] == STANDARD_STYLE.note_size
    assert rc["axes.titlesize"] == STANDARD_STYLE.title_size
    assert rc["axes.grid"] is False and rc["axes.spines.top"] is False


def test_the_axes_and_ticks_use_the_context_weight_and_point_outwards():
    rc = pyplot.rc_parameters(STANDARD_STYLE)
    assert rc["axes.linewidth"] == rc["xtick.major.width"] == STANDARD_STYLE.context_width
    assert rc["xtick.direction"] == rc["ytick.direction"] == "out"


def test_only_one_installed_family_is_named_so_no_missing_weight_warning_appears():
    assert len(pyplot.installed_families(STANDARD_STYLE)) == 1
    assert pyplot.installed_families(PWEZA_STYLE) == ["Inter"]
    assert pyplot.heading_families(PWEZA_STYLE) == ["Poppins"]


def test_a_font_that_is_not_installed_falls_back_to_the_generic_family():
    assert pyplot.available_families("No Such Font", STANDARD_STYLE.modified(fallback=("Also Missing",))) == [
        "sans-serif"
    ]


def test_a_figure_is_not_registered_with_pyplot():
    before = plt.get_fignums()
    figure, axes = pyplot.new_figure(3.0, 2.0)
    assert plt.get_fignums() == before
    assert figure.get_size_inches().tolist() == [3.0, 2.0] and axes.figure is figure


def test_a_styled_figure_places_the_axes_in_the_margins_of_its_panel():
    shape = panel("half", STANDARD_STYLE, aspect=2.0)
    with pyplot.styled_figure(STANDARD_STYLE, shape.width, shape.height, shape) as (figure, axes):
        box = axes.get_position()
        assert box.x0 == pytest.approx(shape.left) and box.y0 == pytest.approx(shape.bottom)
        assert box.width * shape.width / (box.height * shape.height) == pytest.approx(2.0)
        assert figure is not None


def test_a_styled_figure_without_a_panel_keeps_the_default_margins():
    with pyplot.styled_figure(STANDARD_STYLE, 3.0, 2.0) as (_, axes):
        assert axes.get_position().x0 == pytest.approx(0.125)


def test_the_legend_sits_below_the_axis_in_one_row_without_a_frame():
    with pyplot.styled_figure(STANDARD_STYLE, 3.0, 2.0) as (figure, axes):
        axes.plot([0, 1], [0, 1], label="one")
        axes.plot([0, 1], [1, 0], label="two")
        pyplot.legend_below(axes, 2)
        figure.canvas.draw()
        legend = axes.get_legend()
        assert legend is not None
        assert not legend.get_frame_on()
        assert legend.get_window_extent().y1 < axes.get_window_extent().y0


def test_the_titles_are_written_and_an_empty_axis_title_is_left_out():
    with pyplot.styled_figure(STANDARD_STYLE, 3.0, 2.0) as (_, axes):
        pyplot.apply_titles(axes, Titles(title="Load", horizontal="Hour", vertical=""), STANDARD_STYLE)
        assert axes.get_title(loc="left") == "Load"
        assert axes.get_xlabel() == "Hour" and axes.get_ylabel() == ""


def test_direct_labels_are_written_right_of_the_point_with_a_halo_and_the_axis_makes_room():
    from types import SimpleNamespace

    label = SimpleNamespace(text="Forecast", x=9, y=5.0, colour="#0369A1")
    with pyplot.styled_figure(STANDARD_STYLE, 3.0, 2.0) as (_, axes):
        axes.plot([0, 9], [0, 5])
        data_right = axes.get_xlim()[1]
        pyplot.end_labels(axes, [label], 14.0, STANDARD_STYLE)
        text = axes.texts[0]
        assert text.get_text() == "Forecast" and text.get_color() == "#0369A1"
        assert text.get_horizontalalignment() == "left" and text.get_path_effects()
        assert axes.get_xlim()[1] == 14.0 and all(tick <= data_right for tick in axes.get_xticks())


def test_matplotlib_draws_no_tick_marks_like_the_grammar_engines():
    rc = pyplot.rc_parameters(STANDARD_STYLE)
    assert rc["xtick.major.size"] == rc["ytick.major.size"] == 0.0
