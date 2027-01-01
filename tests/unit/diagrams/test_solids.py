from matplotlib.colors import to_rgba
from matplotlib.patches import Ellipse, FancyBboxPatch, Wedge
import matplotlib.pyplot as plt
import pytest

from pweza.diagrams.components import Layout, Shape
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.solids import draw_shape
from pweza.style import STANDARD_STYLE


@pytest.mark.parametrize(("kind", "patch"), [("ellipse", Ellipse), ("bar", FancyBboxPatch), ("wedge", Wedge)])
def test_each_kind_is_drawn_as_its_patch(kind, patch):
    figure, axes = plt.subplots()
    assert isinstance(draw_shape(axes, STANDARD_STYLE, Shape(kind, (0.0, 0.0, 2.0, 1.0))), patch)
    plt.close(figure)


def test_an_unknown_kind_or_role_is_refused():
    figure, axes = plt.subplots()
    with pytest.raises(ValueError, match="unknown shape kind"):
        draw_shape(axes, STANDARD_STYLE, Shape("star", (0.0, 0.0, 1.0, 1.0)))
    with pytest.raises(ValueError, match="unknown diagram role"):
        draw_shape(axes, STANDARD_STYLE, Shape("ellipse", (0.0, 0.0, 1.0, 1.0), "loud"))
    plt.close(figure)


def test_a_solid_shape_without_an_outline_has_no_edge():
    figure, axes = plt.subplots()
    patch = draw_shape(axes, STANDARD_STYLE, Shape("bar", (0.0, 0.0, 2.0, 0.5), "highlight", 0.0, False))
    assert to_rgba(patch.get_edgecolor())[3] == 0.0
    assert patch.get_facecolor()[:3] == pytest.approx(plt.matplotlib.colors.to_rgb(STANDARD_STYLE.palette.highlight))
    plt.close(figure)


def test_a_wedge_ring_has_the_width_asked_for_and_a_raised_shape_sits_above_a_line():
    figure, axes = plt.subplots()
    ring = draw_shape(axes, STANDARD_STYLE, Shape("wedge", (0.0, 0.0, 2.0, 2.0), start=0.0, end=90.0, thickness=0.3))
    assert isinstance(ring, Wedge)
    assert ring.width == pytest.approx(0.3) and ring.r == pytest.approx(1.0)
    flat = draw_shape(axes, STANDARD_STYLE, Shape("ellipse", (0.0, 0.0, 1.0, 1.0)))
    raised = draw_shape(axes, STANDARD_STYLE, Shape("ellipse", (0.0, 0.0, 1.0, 1.0), raised=True))
    assert flat.get_zorder() < 2.0 < raised.get_zorder()
    plt.close(figure)


def test_shapes_scale_and_move_with_their_layout():
    layout = Layout((), (), 2.0, 1.0, shapes=(Shape("wedge", (1.0, 0.0, 2.0, 2.0), thickness=0.5, raised=True),))
    moved = layout.scaled(10.0).moved(1.0, 2.0)
    shape = moved.shapes[0]
    assert shape.box == (11.0, 2.0, 20.0, 20.0) and shape.thickness == 5.0 and shape.raised


def test_draw_layout_draws_the_shapes_of_a_layout():
    figure, axes = plt.subplots()
    draw_layout(axes, STANDARD_STYLE, Layout((), (), 2.0, 1.0, shapes=(Shape("ellipse", (0.0, 0.0, 1.0, 1.0)),)))
    assert len(axes.patches) == 1
    plt.close(figure)
