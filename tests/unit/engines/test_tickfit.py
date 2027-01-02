"""Tests of the fit of tick labels on a matplotlib axes."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.engines.tickfit import fit_tick_labels, is_named, overlapping, shown_labels
from pweza.labels import crowded

pytestmark = pytest.mark.unit

NAMES = pd.DataFrame({"name": [f"Category number {index}" for index in range(14)], "value": np.arange(14) + 1.0})


def renderer_of(figure):
    from matplotlib.backends.backend_agg import FigureCanvasAgg

    return FigureCanvasAgg(figure).get_renderer()


def drawn_texts(figure):
    return [label.get_text() for label in shown_labels(figure.axes[0])]


@pytest.mark.parametrize(
    ("labels", "length", "expected"),
    [
        (["Category number 1"] * 14, 3.9, True),
        (["A", "B", "C"], 3.9, False),
        (["North", "South"], 3.9, False),
        ([], 3.9, False),
    ],
)
def test_names_wider_than_their_slots_are_crowded(labels, length, expected):
    assert crowded(labels, length, 9.0) is expected


def test_long_category_names_on_a_phone_are_turned_upright_and_keep_every_name():
    figure = pw.bar(NAMES, "name", "value", size="phone", backend="matplotlib")
    axes = figure.axes[0]
    assert len(drawn_texts(figure)) == 14
    assert {label.get_rotation() for label in shown_labels(axes)} == {90.0}
    assert not overlapping(
        shown_labels(axes),
        renderer_of(figure),
    )


def test_names_that_fit_stay_flat():
    short = pd.DataFrame({"name": ["North", "South", "East"], "value": [1.0, 2.0, 3.0]})
    figure = pw.bar(short, "name", "value", backend="matplotlib")
    assert {label.get_rotation() for label in shown_labels(figure.axes[0])} == {0.0}


def test_the_bottom_margin_grows_so_that_the_upright_names_stay_inside_the_figure():
    upright = pw.bar(NAMES, "name", "value", size="phone", backend="matplotlib")
    flat = pw.bar(NAMES.head(3).assign(name=["A", "B", "C"]), "name", "value", size="phone", backend="matplotlib")
    assert upright.subplotpars.bottom > flat.subplotpars.bottom
    renderer = renderer_of(upright)
    lowest = min(label.get_window_extent(renderer).y0 for label in upright.axes[0].get_xticklabels())
    assert lowest >= 0


def test_numbers_that_touch_are_thinned_and_never_turned():
    figure, axes = (
        pw.line(pd.DataFrame({"x": range(200), "y": range(200)}), "x", "y", size="phone", backend="matplotlib"),
        None,
    )
    axes = figure.axes[0]
    axes.set_xticks(list(range(0, 200, 5)))
    fit_tick_labels(figure)
    shown = shown_labels(axes)
    assert 2 <= len(shown) < 40 and {label.get_rotation() for label in shown} == {0.0}


def test_categories_are_told_from_numbers_by_their_spacing_and_letters():
    named = pw.bar(NAMES.head(3), "name", "value", backend="matplotlib")
    years = pw.line(pd.DataFrame({"x": [2020, 2021, 2022], "y": [1, 2, 3]}), "x", "y", backend="matplotlib")
    assert is_named(named.axes[0]) and not is_named(years.axes[0])


def test_plotnine_turns_crowded_names_upright_and_leaves_fitting_names_alone():
    crowded_plot = pw.bar(NAMES, "name", "value", size="phone", backend="plotnine")
    fitting_plot = pw.bar(NAMES.head(2).assign(name=["A", "B"]), "name", "value", backend="plotnine")
    assert crowded_plot.theme.themeables["axis_text_x"].properties["rotation"] == 90
    assert "rotation" not in fitting_plot.theme.themeables["axis_text_x"].properties


def test_a_date_axis_without_ticks_gets_ticks_at_the_start_of_months_quarters_or_years():
    days = pd.date_range("2024-01-01", periods=400)
    figure = pw.line(pd.DataFrame({"day": days, "y": range(400)}), "day", "y", size="phone", backend="matplotlib")
    assert drawn_texts(figure)[:2] == ["Jan 2024", "Apr 2024"]
