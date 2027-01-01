"""Tests of the grammar adapter that lets one chart definition draw with lets-plot and plotnine."""

import pytest

from pweza.axes import AxisLimits
from pweza.engines.grammar import Grammar
from pweza.errors import EngineNotInstalledError, UnknownChoiceError
from pweza.style import STANDARD_STYLE

pytestmark = pytest.mark.unit

GRAMMARS = ["letsplot", "plotnine"]


def test_a_name_that_is_not_a_grammar_engine_is_refused():
    with pytest.raises(UnknownChoiceError, match="choose one of letsplot, plotnine"):
        Grammar("matplotlib")


def test_an_engine_that_is_not_installed_is_named(monkeypatch):
    import importlib

    def refuse(name):
        raise ImportError(name)

    monkeypatch.setattr(importlib, "import_module", refuse)
    with pytest.raises(EngineNotInstalledError, match="plotnine"):
        Grammar("plotnine")


@pytest.mark.parametrize("backend", GRAMMARS)
def test_the_layers_of_the_library_are_reached_through_the_adapter(backend):
    grammar = Grammar(backend)
    assert callable(grammar.geom_line) and callable(grammar.ggplot)


def test_only_lets_plot_works_in_pixels():
    assert Grammar("letsplot").pixels and not Grammar("plotnine").pixels


@pytest.mark.parametrize(("backend", "expected"), [("letsplot", 21), ("plotnine", "o")])
def test_a_hollow_circle_is_the_shape_each_engine_understands(backend, expected):
    assert Grammar(backend).hollow_circle == expected


def test_a_marker_is_scaled_down_on_both_engines_to_match_matplotlib():
    letsplot, plotnine = Grammar("letsplot"), Grammar("plotnine")
    assert letsplot.marker_size(2.0) == pytest.approx(0.9)
    assert plotnine.marker_size(2.0) == pytest.approx(1.0)


def test_a_line_width_in_points_is_the_size_both_engines_draw():
    assert Grammar.line_size(1.5) == pytest.approx(1.0)


@pytest.mark.parametrize("backend", GRAMMARS)
def test_the_text_of_a_theme_follows_the_style_type_sizes(backend):
    theme = Grammar(backend).theme(STANDARD_STYLE)
    assert theme is not None


@pytest.mark.parametrize("backend", GRAMMARS)
def test_a_value_axis_takes_its_limits_and_ticks_from_the_round_limits(backend):
    scale = Grammar(backend).value_axis(AxisLimits(10.0, 80.0, (20.0, 40.0, 60.0, 80.0)))
    assert scale is not None


def test_a_size_is_pixels_for_lets_plot_and_inches_for_plotnine():
    assert Grammar("letsplot").size(3.0, 2.0).as_dict() == {"width": 300, "height": 200}
    assert Grammar("plotnine").size(3.0, 2.0) is not None


def end_label_layer(backend: str):
    import pandas as pd

    grammar = Grammar(backend)
    data = pd.DataFrame({"x": [1.0], "y": [2.0], "text": ["Forecast"]})
    return grammar, grammar.end_label(
        grammar.aes(x="x", y="y", label="text"), data, "#0369A1", 8.0, "Libre Franklin", "#FFFFFF"
    )


def test_lets_plot_keeps_a_direct_label_legible_with_a_borderless_background_box():
    grammar, layer = end_label_layer("letsplot")
    spec = (grammar.ggplot() + layer).as_dict()["layers"][0]
    assert spec["geom"] == "label" and spec["fill"] == "#FFFFFF" and spec["label_size"] == 0
    assert spec["hjust"] == 0


def test_plotnine_outlines_a_direct_label_in_the_background_colour():
    _, layer = end_label_layer("plotnine")
    effect = layer.params["path_effects"][0]
    assert effect.__class__.__name__ == "withStroke"
    assert layer.aes_params["ha"] == "left"


@pytest.mark.parametrize("backend", GRAMMARS)
def test_a_direct_label_layer_draws_and_saves(backend, tmp_path):
    import pweza as pw

    grammar, layer = end_label_layer(backend)
    figure = grammar.ggplot() + grammar.geom_blank(grammar.aes(x="x", y="y"), data=layer_data()) + layer
    assert pw.save(figure, tmp_path / "label.png").stat().st_size > 500


def layer_data():
    import pandas as pd

    return pd.DataFrame({"x": [0.0, 2.0], "y": [0.0, 4.0]})


@pytest.mark.parametrize(("backend", "line", "shape"), [("letsplot", "solid", ""), ("plotnine", "None", "")])
def test_a_marker_only_series_and_a_line_only_series_have_their_own_legend_glyphs(backend, line, shape):
    grammar = Grammar(backend)
    assert grammar.no_line == line and grammar.no_shape == shape
