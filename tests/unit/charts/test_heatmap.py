"""Tests of the heatmap: its colour scales, the symmetric limits and the contrast of each printed number."""

import numpy as np
import pandas as pd
import pytest

import pweza as pw
from pweza.charts.heatmap import HeatmapSpec, cell_aspect, scale_anchors, scale_limits, text_colours, tile_colours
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
    palette = pw.preset("ocean").palette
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
    assert {text.get_fontsize() for text in texts} == {pw.preset("ocean").label_size}


def test_an_unknown_scale_is_refused_before_drawing(signed):
    with pytest.raises(UnknownChoiceError, match="colour scale"):
        pw.heatmap(signed, "horizon", "model", "change", scale="rainbow", backend="matplotlib")


QUALITY_PRESETS = ["ocean", "night", "pweza", "journal", "lagoon", "web"]
SCALES = ["sequential", "diverging", "worst_best", "coverage"]
GREYSCALE_GAP = 20.0  # lightness points between the two ends of a signed scale, for a greyscale print


def tile_samples(preset: str, scale: str) -> list[str]:
    from pweza.colour import sample

    anchors = pw.preset(preset).palette.scale(scale)
    return [sample(anchors, share) for share in np.linspace(0.0, 1.0, 21)]


@pytest.mark.parametrize("scale", SCALES)
@pytest.mark.parametrize("preset", QUALITY_PRESETS)
def test_the_number_on_every_tile_of_every_scale_reaches_the_contrast_for_small_text(preset, scale):
    from pweza.charts.heatmap import READABLE_CONTRAST, readable_on
    from pweza.colour import contrast_ratio

    palette = pw.preset(preset).palette
    for tile in tile_samples(preset, scale):
        text = readable_on(tile, palette.ink, palette.background)
        assert contrast_ratio(text, tile) >= READABLE_CONTRAST, (tile, text)


@pytest.mark.parametrize("scale", ["diverging", "coverage"])
@pytest.mark.parametrize("preset", QUALITY_PRESETS)
def test_the_two_ends_of_a_signed_scale_stay_apart_under_every_colour_vision_deficiency(preset, scale):
    from pweza.colour import colour_distance

    ends = tile_samples(preset, scale)
    for deficiency in ("protanopia", "deuteranopia", "tritanopia"):
        assert colour_distance(ends[0], ends[-1], deficiency) >= 15.0, deficiency


@pytest.mark.parametrize("scale", ["diverging", "coverage"])
@pytest.mark.parametrize("preset", ["ocean", "pweza", "journal", "lagoon", "web"])
def test_the_two_ends_of_a_signed_scale_differ_in_lightness_for_a_greyscale_print(preset, scale):
    from pweza.colour import lightness

    ends = tile_samples(preset, scale)
    assert abs(lightness(ends[0]) - lightness(ends[-1])) >= GREYSCALE_GAP


WINNERS = pd.DataFrame(
    {
        "score": ["a", "b", "a", "b"],
        "feeder": ["x", "x", "y", "y"],
        "p": [0.01, 0.40, 0.03, 0.20],
        "winner": ["new", "neither", "old", "neither"],
    }
)
WINNER_COLOURS = {"new": "#0369A1", "old": "#E26029", "neither": "#CED4DA"}


def test_tiles_filled_by_category_take_the_colour_of_their_category_in_the_order_of_the_colours():
    from pweza.charts.heatmap import category_fills

    names, fills = category_fills(WINNERS, "winner", WINNER_COLOURS, pw.current_style().palette)
    assert names == ("new", "old", "neither")
    assert fills == ("#0369A1", "#E26029", "#CED4DA")


def test_categories_without_colours_take_the_palette_categories_in_order_of_first_appearance():
    from pweza.charts.heatmap import category_fills

    palette = pw.current_style().palette
    names, fills = category_fills(WINNERS, "winner", None, palette)
    assert names == ("new", "neither", "old")
    assert fills == tuple(palette.categories(3))


def test_a_category_with_no_colour_is_refused_and_no_category_column_means_no_fills():
    from pweza.charts.heatmap import category_fills

    with pytest.raises(ValueError, match="no colour for"):
        category_fills(WINNERS, "winner", {"new": "#000000"}, pw.current_style().palette)
    assert category_fills(WINNERS, None, None, pw.current_style().palette) == ((), ())


def test_the_matplotlib_tiles_show_the_category_grid_and_a_legend_names_the_categories():
    figure = pw.heatmap(WINNERS, "score", "feeder", "p", fill_by="winner", colours=WINNER_COLOURS, backend="matplotlib")
    axes = figure.axes[0]
    assert axes.images[0].get_array().tolist() == [[0, 2], [1, 2]]
    assert [text.get_text() for text in axes.get_legend().get_texts()] == ["New", "Old", "Neither"]
    assert [text.get_text() for text in axes.texts] == ["0.01", "0.40", "0.03", "0.20"]


def test_every_engine_draws_a_heatmap_filled_by_category(backend):
    figure = pw.heatmap(WINNERS, "score", "feeder", "p", fill_by="winner", colours=WINNER_COLOURS, backend=backend)
    assert figure is not None


@pytest.fixture
def sparse() -> pd.DataFrame:
    return pd.DataFrame(
        [("1", "1", 0.0), ("1", "2", 0.9), ("2", "1", 0.0), ("2", "2", 0.4)], columns=["last", "first", "share"]
    )


def test_the_sequential_scale_starts_at_the_background_when_asked(sparse):
    palette = pw.OCEAN
    plain = HeatmapSpec("last", "first", "share", [], [], 2)
    blank = HeatmapSpec("last", "first", "share", [], [], 2, from_background=True)
    assert scale_anchors(palette, plain)[0] != palette.background
    assert scale_anchors(palette, blank) == [palette.background, palette.subject]


def test_a_zero_tile_is_the_background_colour_and_the_largest_is_the_subject(sparse):
    spec = HeatmapSpec("last", "first", "share", [], [], 2, from_background=True)
    tiles = tile_colours(sparse["share"], scale_anchors(pw.OCEAN, spec), (0.0, 0.9))
    assert (tiles.iloc[0], tiles.iloc[1]) == (pw.OCEAN.background, pw.OCEAN.subject)


@pytest.mark.parametrize("backend", BACKENDS)
def test_a_blank_start_draws_on_every_engine(sparse, backend, tmp_path):
    figure = pw.heatmap(sparse, "last", "first", "share", from_background=True, backend=backend)
    assert pw.save(figure, tmp_path / f"blank-{backend}.png").stat().st_size > 2000


def test_the_number_on_a_blank_tile_is_still_readable(sparse):
    spec = HeatmapSpec("last", "first", "share", [], [], 2, from_background=True)
    tiles = tile_colours(sparse["share"], scale_anchors(pw.OCEAN, spec), (0.0, 0.9))
    inks = text_colours(tiles, pw.OCEAN.ink, pw.OCEAN.background)
    assert all(contrast_ratio(ink, tile) >= 4.5 for ink, tile in zip(inks, tiles, strict=True))


def test_a_blank_start_is_refused_for_other_scales_and_for_categories(sparse):
    with pytest.raises(ValueError, match="from_background"):
        pw.heatmap(sparse, "last", "first", "share", scale="diverging", from_background=True)
    with pytest.raises(ValueError, match="from_background"):
        pw.heatmap(sparse.assign(kind="a"), "last", "first", "share", fill_by="kind", from_background=True)
