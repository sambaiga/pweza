"""Tests of the reference line, the extremum, bold text, the legend below and the tick fit."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza import toolkit as tk

pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clean_state():
    pw.reset()
    tk.use_file_backend()
    yield
    pw.reset()


def test_a_reference_line_is_dotted_grey_and_horizontal_or_vertical():
    _, axes = tk.new_panel()
    tk.reference_line(axes, 3.0, "Mean")
    tk.reference_line(axes, 5.0, horizontal=False)
    horizontal, vertical = axes.lines
    assert horizontal.get_linestyle() == ":" and horizontal.get_ydata()[0] == 3.0 and horizontal.get_label() == "Mean"
    assert vertical.get_xdata()[0] == 5.0


def test_an_extremum_is_ringed_in_the_highlight_and_labelled():
    _, axes = tk.new_panel()
    tk.annotate_extremum(axes, 2.0, 7.0, "Peak")
    ring = axes.lines[0]
    assert ring.get_markerfacecolor() == "none" and ring.get_markeredgecolor() == pw.current_style().palette.highlight
    assert [text.get_text() for text in axes.texts] == ["Peak"]


def test_bold_is_a_font_weight_and_under_latex_a_command():
    import matplotlib as mpl

    assert tk.bold("Best") == {"s": "Best", "fontweight": "bold"}
    with mpl.rc_context({"text.usetex": True}):
        assert tk.bold("Best") == {"s": r"\textbf{Best}"}


def test_the_legend_goes_below_the_axes_with_a_column_for_each_entry():
    _, axes = tk.new_panel()
    axes.plot([0, 1], label="a")
    axes.plot([1, 0], label="b")
    tk.legend_below(axes)
    legend = axes.get_legend()
    assert legend is not None and legend._ncols == 2
    tk.legend_below(axes, 1)
    assert axes.get_legend()._ncols == 1


def test_fit_ticks_thins_date_labels_that_touch_on_a_figure_of_your_own():
    days = pd.date_range("2022-01-01", "2024-01-01")
    figure, axes = tk.new_panel(0.48, 0.62)
    axes.plot(days, np.arange(len(days)))
    tk.date_axis(axes, "months")
    tk.fit_ticks(figure)
    shown = [label for label in axes.get_xticklabels() if label.get_text() and label.get_visible()]
    assert 2 <= len(shown) < 25
