"""Tests of the heatmap: its colour scales, the symmetric limits and the contrast of each printed number."""

import pandas as pd
import pytest

import pweza as pw
from pweza.charts.heatmap import cell_aspect, scale_limits, text_colours, tile_colours
from pweza.colour import contrast_ratio
from pweza.errors import UnknownChoiceError

pytestmark = pytest.mark.unit

BACKENDS = ["matplotlib", "letsplot", "plotnine"]
SCALES = ["sequential", "diverging", "worst_best", "coverage"]


@pytest.fixture
def signed() -> pd.DataFrame:
    rows = [
        (model, horizon, value)
        for model, values in {"a": [-0.3, 0.0, 0.2], "b": [0.1, -0.1, 0.4]}.items()
        for horizon, value in zip(["1 h", "6 h", "24 h"], values, strict=True)
    ]
    return pd.DataFrame(rows, columns=["model", "horizon", "change"])


@pytest.mark.parametrize(("columns", "rows", "expected"), [(8, 4, 3.0), (2, 4, 1.0), (4, 4, 1.7), (3, 0, 3.0)])
def test_a_matrix_is_as_wide_as_its_cells_need_within_limits(columns, rows, expected):
    assert cell_aspect(columns, rows) == pytest.approx(expected)


def test_a_diverging_scale_is_symmetric_about_zero_whatever_the_data():
    assert scale_limits(pd.Series([-1.0, 3.0]), "diverging", None) == (-3.0, 3.0)


def test_a_centre_makes_any_scale_symmetric_about_it():
    assert scale_limits(pd.Series([0.78, 0.97]), "coverage", 0.9) == pytest.approx((0.78, 1.02))


def test_a_scale_without_a_centre_runs_from_the_smallest_to_the_largest_value():
    assert scale_limits(pd.Series([2.0, 6.0]), "sequential", None) == (2.0, 6.0)


def test_a_constant_matrix_still_has_a_scale():
    assert scale_limits(pd.Series([0.5, 0.5]), "diverging", None) == (-0.5, 0.5)
    assert scale_limits(pd.Series([0.9, 0.9]), "coverage", 0.9) == pytest.approx((-0.1, 1.9))
    assert tile_colours(pd.Series([0.5, 0.5]), ["#000000", "#FFFFFF"], (0.5, 0.5)).tolist() == ["#000000", "#000000"]


def test_a_tile_has_the_anchor_colour_at_each_end_and_the_middle_one_at_the_centre():
    anchors = ["#0369A1", "#FFFFFF", "#E26029"]
    colours = tile_colours(pd.Series([-1.0, 0.0, 1.0]), anchors, (-1.0, 1.0))
    assert colours.tolist() == anchors


def test_a_number_is_ink_on_a_pale_tile_and_white_on_a_dark_one():
    assert text_colours(pd.Series(["#FFFFFF", "#000000"]), "#111111", "#FFFFFF").tolist() == ["#111111", "#FFFFFF"]


def test_a_number_is_whichever_colour_reads_better_on_a_mid_tone_tile():
    tile = "#7DD3FC"
    chosen = text_colours(pd.Series([tile]), "#1E293B", "#FFFFFF").iloc[0]
    assert contrast_ratio(chosen, tile) == max(contrast_ratio("#1E293B", tile), contrast_ratio("#FFFFFF", tile))


@pytest.mark.parametrize("scale", SCALES)
def test_every_printed_number_reaches_three_to_one_on_its_tile_on_every_scale(signed, scale):
    palette = pw.preset("standard").palette
    values = signed["change"]
    tiles = tile_colours(values, palette.scale(scale), scale_limits(values, scale, 0.0))
    inks = text_colours(tiles, palette.ink, palette.background)
    assert all(contrast_ratio(ink, tile) >= 3.0 for ink, tile in zip(inks, tiles, strict=True))


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("scale", SCALES)
def test_every_scale_draws_on_every_engine(signed, backend, scale, tmp_path):
    figure = pw.heatmap(signed, "horizon", "model", "change", scale=scale, centre=0.0, backend=backend)
    assert pw.save(figure, tmp_path / "heatmap.png").stat().st_size > 2000


def test_the_matplotlib_scale_is_symmetric_about_the_centre(signed):
    image = pw.heatmap(signed, "horizon", "model", "change", scale="diverging", backend="matplotlib").axes[0].images[0]
    low, high = image.get_clim()
    assert low == pytest.approx(-high) and high == pytest.approx(0.4)


def test_the_numbers_are_set_at_the_label_size_of_the_style(signed):
    texts = pw.heatmap(signed, "horizon", "model", "change", backend="matplotlib").axes[0].texts
    assert {text.get_fontsize() for text in texts} == {pw.preset("standard").label_size}


def test_an_unknown_scale_is_refused_before_drawing(signed):
    with pytest.raises(UnknownChoiceError, match="colour scale"):
        pw.heatmap(signed, "horizon", "model", "change", scale="rainbow", backend="matplotlib")
