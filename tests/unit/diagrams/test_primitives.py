"""Tests of the diagram primitives: lines, badges, plot areas, fills, text fitting, units and cropping."""

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
from matplotlib.textpath import TextPath
import numpy as np
import pytest

import pweza as pw
from pweza.diagrams import (
    Layout,
    PlotArea,
    draw_badge,
    draw_bracket,
    draw_card,
    draw_curved_arrow,
    draw_gradient,
    draw_leader,
    draw_line,
    draw_pill,
    fit_size,
    flow_layout,
    inches_to_millimetres,
    millimetres_to_inches,
)
from pweza.diagrams.lines import line_colour
from pweza.diagrams.sheet import overhangs
from pweza.engines.pyplot import installed_families
from pweza.style import OCEAN_STYLE

PALETTE = OCEAN_STYLE.palette


@pytest.fixture
def sheet():
    return pw.canvas(6, 3)


def hex_of(colour) -> str:
    return to_hex(colour).upper()


def test_millimetres_and_inches_convert_both_ways():
    assert millimetres_to_inches(25.4) == pytest.approx(1.0)
    assert inches_to_millimetres(millimetres_to_inches(158.0)) == pytest.approx(158.0)


def test_line_colour_defaults_to_muted_grey_and_follows_a_role():
    assert line_colour(OCEAN_STYLE, None) == PALETTE.grey_dark
    assert line_colour(OCEAN_STYLE, "highlight") == PALETTE.highlight
    with pytest.raises(ValueError, match="unknown diagram role"):
        line_colour(OCEAN_STYLE, "danger")


def test_a_curved_arrow_bends_by_the_given_share(sheet):
    draw_curved_arrow(sheet.axes, OCEAN_STYLE, (1, 1), (3, 2), bend=0.3, role="highlight")
    arrow = next(patch for patch in sheet.axes.patches if isinstance(patch, FancyArrowPatch))
    assert arrow.get_connectionstyle().rad == pytest.approx(0.3)
    assert hex_of(arrow.get_edgecolor()) == PALETTE.highlight.upper()


def test_a_bracket_has_a_head_at_both_ends(sheet):
    draw_bracket(sheet.axes, OCEAN_STYLE, (1, 1), (3, 1))
    annotation = sheet.axes.texts[0]
    assert annotation.arrow_patch.get_arrowstyle().__class__.__name__ == "CurveFilledAB"


def test_leaders_and_lines_are_drawn_solid_or_dashed(sheet):
    draw_leader(sheet.axes, OCEAN_STYLE, (1, 1), (2, 2))
    draw_line(sheet.axes, OCEAN_STYLE, (1, 1), (3, 1), dashed=True)
    draw_line(sheet.axes, OCEAN_STYLE, (1, 2), (3, 2), role="subject")
    leader, dashed, solid = sheet.axes.lines
    assert leader.get_linestyle() == "-" and dashed.get_linestyle() == "--" and solid.get_linestyle() == "-"
    assert hex_of(solid.get_color()) == PALETTE.subject.upper()


def test_a_filled_badge_is_solid_and_a_ring_is_white(sheet):
    sheet.badge((1, 1), "gear")
    sheet.badge((2, 1), "gear", role="highlight", filled=False)
    solid, ring = [patch for patch in sheet.axes.patches if isinstance(patch, Circle)]
    assert hex_of(solid.get_facecolor()) == PALETTE.subject.upper()
    assert hex_of(ring.get_facecolor()) == PALETTE.background.upper()
    assert hex_of(ring.get_edgecolor()) == PALETTE.highlight.upper()
    glyphs = [
        drawn
        for drawn in sheet.axes.texts
        if str(drawn.get_fontproperties().get_file()).endswith("bootstrap-icons.ttf")
    ]
    assert len(glyphs) == 2


def test_a_badge_rejects_an_unknown_icon(sheet):
    with pytest.raises(KeyError, match="no Bootstrap icon"):
        draw_badge(sheet.axes, OCEAN_STYLE, (1, 1), "zzzzzzzz")


def test_a_card_is_white_with_an_edge_or_a_pale_tint_without_one(sheet):
    white = draw_card(sheet.axes, OCEAN_STYLE, (0, 0, 2, 1))
    tinted = draw_card(sheet.axes, OCEAN_STYLE, (2, 0, 2, 1), role="highlight")
    assert hex_of(white.get_facecolor()) == PALETTE.background.upper()
    assert hex_of(white.get_edgecolor()) == PALETTE.rule.upper()
    assert hex_of(tinted.get_facecolor()) == PALETTE.role_tint("highlight", 0.88).upper()
    assert tinted.get_edgecolor()[3] == 0


def test_a_pill_is_fully_rounded_and_labelled(sheet):
    pill = draw_pill(sheet.axes, OCEAN_STYLE, (1, 1, 1.5, 0.4), "MAE 0.81", role="support")
    assert isinstance(pill, FancyBboxPatch) and "MAE 0.81" in [drawn.get_text() for drawn in sheet.axes.texts]
    assert pill.get_boxstyle().rounding_size == pytest.approx(0.2)


def test_the_plot_area_maps_data_to_the_canvas_with_arrays_or_lists():
    area = PlotArea(None, OCEAN_STYLE, (1.0, 2.0, 4.0, 2.0), (0.0, 10.0), (0.0, 1.0))
    horizontal, vertical = area.map(np.array([0, 5, 10]), [0, 0.5, 1])
    assert horizontal.tolist() == [1.0, 3.0, 5.0] and vertical.tolist() == [2.0, 3.0, 4.0]
    below, _ = area.map([-10], [0])
    assert below[0] == pytest.approx(-3.0)  # values outside the range extrapolate, they are not clipped


def test_a_plot_area_needs_a_range_with_width():
    with pytest.raises(ValueError, match="range with width"):
        PlotArea(None, OCEAN_STYLE, (0, 0, 1, 1), xlim=(2.0, 2.0))


def test_the_plot_area_draws_frame_line_points_and_title(sheet):
    area = sheet.plot_area((1, 0.6, 3, 1.5), xlim=(0, 24), ylim=(0, 10))
    area.frame("Hour", "Load")
    area.line(np.arange(24), np.linspace(1, 9, 24), role="highlight")
    area.points([6, 12], [4, 6])
    area.title("(a) Load", "Net of PV")
    axis_lines, data_line = sheet.axes.lines[:2], sheet.axes.lines[2]
    assert len(axis_lines) == 2 and hex_of(data_line.get_color()) == PALETTE.highlight.upper()
    labels = [drawn.get_text() for drawn in sheet.axes.texts]
    assert labels == ["Hour", "Load", "(a) Load", "Net of PV"]
    assert len(sheet.axes.collections) == 1


def test_a_gradient_is_vector_bands_that_run_from_start_to_end(sheet):
    limits = (sheet.axes.get_xlim(), sheet.axes.get_ylim())
    draw_gradient(sheet.axes, (0, 0, 6, 3), "#000000", "#FFFFFF", steps=10)
    bands = [patch for patch in sheet.axes.patches if isinstance(patch, Rectangle)]
    assert len(bands) == 10
    assert hex_of(bands[0].get_facecolor()) == "#000000" and hex_of(bands[-1].get_facecolor()) == "#FFFFFF"
    assert sum(block.get_height() for block in bands) == pytest.approx(3.0)
    assert (sheet.axes.get_xlim(), sheet.axes.get_ylim()) == limits


def test_a_horizontal_gradient_splits_the_width(sheet):
    draw_gradient(sheet.axes, (1, 0, 4, 3), "#000000", "#FFFFFF", vertical=False, steps=4)
    bands = [patch for patch in sheet.axes.patches if isinstance(patch, Rectangle)]
    assert sum(block.get_width() for block in bands) == pytest.approx(4.0) and bands[0].get_height() == pytest.approx(
        3.0
    )


def test_a_gradient_on_the_canvas_can_be_raised_above_a_card(sheet):
    sheet.card((0, 0, 4, 2), role="subject")
    sheet.gradient((0.5, 0.5, 2, 0.3), "#000000", "#FFFFFF", vertical=False, zorder=2)
    sheet.gradient((0.5, 1.0, 2, 0.3), "#000000", "#FFFFFF", vertical=False)
    orders = {patch.get_zorder() for patch in sheet.axes.patches if isinstance(patch, Rectangle)}
    assert orders == {0, 2}
    assert sheet.axes.patches[0].get_zorder() == 1


def test_a_gradient_needs_two_steps(sheet):
    with pytest.raises(ValueError, match="at least two steps"):
        draw_gradient(sheet.axes, (0, 0, 1, 1), "#000000", "#FFFFFF", steps=1)


def test_fit_size_makes_the_ink_exactly_as_wide_as_asked_and_the_drawn_text_close_to_it(sheet):
    text = "Probabilistic forecasting"
    size = fit_size(text, 3.0, OCEAN_STYLE)
    font = FontProperties(family=installed_families(OCEAN_STYLE))
    ink = TextPath((0, 0), text, size=size, prop=font).get_extents().width / 72.0
    assert ink == pytest.approx(3.0, rel=1e-6)
    label = sheet.axes.text(0, 1, text, fontsize=size, fontfamily=installed_families(OCEAN_STYLE))
    FigureCanvasAgg(sheet.figure)
    drawn = label.get_window_extent(sheet.figure.canvas.get_renderer()).width / sheet.figure.dpi
    assert (
        3.0 * 0.97 <= drawn <= 3.0 * 1.08
    )  # side bearings and hinting move it a few percent, whichever font is installed


def test_fit_size_scales_with_the_width_and_the_unit():
    assert fit_size("Title", 4.0, OCEAN_STYLE) == pytest.approx(2 * fit_size("Title", 2.0, OCEAN_STYLE))
    assert fit_size("Title", 50.8, OCEAN_STYLE, scale=25.4) == pytest.approx(fit_size("Title", 2.0, OCEAN_STYLE))
    assert fit_size("Title", 2.0, OCEAN_STYLE, bold=True) < fit_size("Title", 2.0, OCEAN_STYLE)


@pytest.mark.parametrize(
    ("text", "width", "message"),
    [("", 1.0, "empty"), ("   ", 1.0, "empty"), ("ok", 0.0, "positive"), ("ok", -1.0, "positive")],
)
def test_fit_size_rejects_nothing_to_fit(text, width, message):
    with pytest.raises(ValueError, match=message):
        fit_size(text, width, OCEAN_STYLE)


def test_a_layout_scales_every_length():
    layout = flow_layout(["a", "b"], width=3.0, title="T")
    bigger = layout.scaled(25.4)
    assert bigger.width == pytest.approx(3.0 * 25.4) and bigger.title == "T"
    assert bigger.blocks[1].box == pytest.approx(tuple(value * 25.4 for value in layout.blocks[1].box))
    assert bigger.links[0].points[1][0] == pytest.approx(layout.links[0].points[1][0] * 25.4)
    assert layout.scaled(1.0) == layout and isinstance(bigger, Layout)


def test_a_millimetre_canvas_has_the_right_figure_size_and_units():
    page = pw.canvas(158, 60, unit="mm")
    assert page.figure.get_size_inches() == pytest.approx((158 / 25.4, 60 / 25.4))
    assert page.axes.get_xlim() == (0, 158) and page.scale == pytest.approx(25.4)
    assert pw.canvas(unit="mm").width == pytest.approx(6.30 * 25.4)
    with pytest.raises(ValueError, match="unit must be one of"):
        pw.canvas(1, 1, unit="cm")


def block_labels_inside(figure) -> list[bool]:
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    axes = figure.axes[0]
    blocks = [patch for patch in axes.patches if isinstance(patch, FancyBboxPatch)]
    inside = []
    for text in axes.texts:
        box = text.get_window_extent(renderer).transformed(axes.transData.inverted())
        owner = next(
            (
                block
                for block in blocks
                if block.get_x() <= box.x0 + 1e-6 and box.x1 <= block.get_x() + block.get_width() + 1e-6
            ),
            None,
        )
        if owner is None:  # a title or an arrow label belongs to no block
            continue
        inside.append(box.y0 >= owner.get_y() - 1e-6 and box.y1 <= owner.get_y() + owner.get_height() + 1e-6)
    return inside


def test_the_same_layout_looks_the_same_on_an_inch_and_a_millimetre_canvas():
    layout = flow_layout(["Smart meter readings", "Quantile regression forest"], width=5.0, icons=["gear", None])
    inch = pw.canvas(5.0, layout.height)
    inch.place(layout)
    millimetre = pw.canvas(5.0 * 25.4, layout.height * 25.4, unit="mm")
    millimetre.place(layout)
    assert all(block_labels_inside(inch.figure)) and all(block_labels_inside(millimetre.figure))
    inch_blocks = [patch for patch in inch.axes.patches if isinstance(patch, FancyBboxPatch)]
    millimetre_blocks = [patch for patch in millimetre.axes.patches if isinstance(patch, FancyBboxPatch)]
    assert len(inch_blocks) == len(millimetre_blocks) == 2
    for first, second in zip(inch_blocks, millimetre_blocks, strict=True):
        assert second.get_width() == pytest.approx(first.get_width() * 25.4)
    assert [drawn.get_text() for drawn in inch.axes.texts] == [drawn.get_text() for drawn in millimetre.axes.texts]


def test_builders_draw_into_a_millimetre_axes():
    page = pw.canvas(158, 60, unit="mm")
    pw.flow(["Data", "Model"], width=3.0, axes=page.axes, origin=(10, 10), scale=25.4, title="Panel")
    blocks = [patch for patch in page.axes.patches if isinstance(patch, FancyBboxPatch)]
    assert blocks[0].get_x() > 10 and blocks[0].get_width() > 25.4
    assert all(block_labels_inside(page.figure))


def test_overhangs_tolerates_a_small_margin():
    box = (0.0, 1.0, 0.0, 1.0)
    assert not overhangs((0.0, 0.0, 1.05, 1.0), box, 0.1)
    assert overhangs((0.0, 0.0, 1.2, 1.0), box, 0.1)
    assert overhangs((0.0, -0.5, 1.0, 1.0), box, 0.1)
    assert overhangs((0.0, 0.0, 1.0, 1.5), box, 0.1)


def drawn_panels():
    page = pw.canvas(120, 40, unit="mm")
    page.header("(a) First", "left panel", position=(4, 34))
    page.header("(b) Second", "right panel", position=(64, 34))
    page.block((4, 6, 50, 20), "Left block")
    page.block((64, 6, 50, 20), "Right block")
    return page


def test_crop_keeps_one_panel_at_its_authored_scale_and_drops_the_rest():
    page = drawn_panels()
    figure = page.crop((0, 60, 0, 40))
    assert figure.get_size_inches() == pytest.approx((60 / 25.4, 40 / 25.4))
    assert page.axes.get_xlim() == (0, 60)
    kept = [drawn.get_text() for drawn in page.axes.texts]
    assert "Left block" in " ".join(kept).replace("\n", " ")
    assert not any("Right" in drawn for drawn in kept) and not any(drawn.startswith("(") for drawn in kept)


def test_crop_can_keep_tags_and_enlarge_the_drawing():
    page = drawn_panels()
    page.crop((0, 60, 0, 40), zoom=2.0, drop_tags=False)
    assert page.figure.get_size_inches() == pytest.approx((2 * 60 / 25.4, 2 * 40 / 25.4))
    assert any(drawn.get_text().startswith("(a)") for drawn in page.axes.texts)


@pytest.mark.parametrize("box", [(10, 10, 0, 5), (10, 5, 0, 5), (0, 5, 5, 5), (0, 5, 6, 5)])
def test_crop_rejects_a_box_without_area(box):
    with pytest.raises(ValueError, match="no area"):
        drawn_panels().crop(box)


def test_an_arrow_takes_a_role_and_a_weight_and_a_heavy_one_has_a_larger_head():
    sheet = pw.canvas(3.0, 2.0)
    sheet.arrow([(0.5, 0.5), (0.5, 1.5)], role="highlight", weight=4.0)
    sheet.arrow([(1.5, 0.5), (1.5, 1.5)])
    heavy, thin = [patch for patch in sheet.axes.patches if isinstance(patch, FancyArrowPatch)]
    assert heavy.get_linewidth() == pytest.approx(4.0)
    assert thin.get_linewidth() == pytest.approx(0.8)
    assert heavy.get_mutation_scale() > thin.get_mutation_scale()
    assert to_hex(heavy.get_edgecolor()) == to_hex(sheet.style.palette.highlight)


def test_an_arrow_with_no_weight_above_zero_is_refused():
    sheet = pw.canvas(3.0, 2.0)
    with pytest.raises(ValueError, match="positive weight"):
        sheet.arrow([(0.5, 0.5), (0.5, 1.5)], weight=0.0)
