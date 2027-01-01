import subprocess
import sys

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import FancyBboxPatch
import pytest

import pweza as pw
from pweza.diagrams.layout import characters_per_line, share_row, text_height, wrap_text
from pweza.diagrams.shapes import role_colour
from pweza.style import STANDARD_STYLE

STEPS = ["Smart meter readings", "Feature engineering", "Quantile regression forest", "Calibrated forecast"]


def texts_inside_blocks(figure) -> list[tuple[str, bool]]:
    """Each block label with whether its drawn text stays inside the block's edges."""
    FigureCanvasAgg(figure)
    renderer = figure.canvas.get_renderer()
    axes = figure.axes[0]
    blocks = [patch for patch in axes.patches if isinstance(patch, FancyBboxPatch)]
    result = []
    for text in axes.texts:
        if not text.get_text():
            continue
        box = text.get_window_extent(renderer).transformed(axes.transData.inverted())
        for block in blocks:
            left, bottom = block.get_x(), block.get_y()
            if left <= box.x0 + 1e-6 and box.x1 <= left + block.get_width() + 1e-6 and bottom <= box.y0:
                result.append((text.get_text(), box.y1 <= bottom + block.get_height() + 1e-6))
                break
    return result


def test_flow_returns_a_figure_not_registered_with_pyplot():
    import matplotlib.pyplot as plt

    before = plt.get_fignums()
    figure = pw.flow(STEPS, highlight=2, title="Pipeline", subtitle="From meters to a forecast")
    assert type(figure).__name__ == "Figure" and plt.get_fignums() == before


@pytest.mark.parametrize("size", ["column", "slide"])
def test_labels_stay_inside_their_blocks(size):
    fits = texts_inside_blocks(pw.flow(STEPS, size=size, links=["clean", "fit", "calibrate"]))
    assert len(fits) == len(STEPS) and all(inside for _, inside in fits)


def test_stack_labels_stay_inside(tmp_path):
    figure = pw.stack(["Application", "Library", "Engine"], links=["calls", "draws"], title="Layers")
    fits = texts_inside_blocks(figure)
    assert {name for name, _ in fits} >= {"Application", "Library", "Engine"}
    assert all(inside for name, inside in fits if name in {"Application", "Library", "Engine"})
    assert pw.save(figure, tmp_path / "stack.svg").stat().st_size > 0


def test_highlight_uses_the_highlight_colour():
    figure = pw.flow(["a", "b", "c"], highlight=1)
    accents = [patch.get_facecolor() for patch in figure.axes[0].patches if type(patch).__name__ == "Rectangle"]
    from matplotlib.colors import to_hex

    assert [to_hex(colour).upper() for colour in accents].count(STANDARD_STYLE.palette.highlight.upper()) == 1


def test_arguments_are_checked():
    with pytest.raises(ValueError, match="between 1 and 6"):
        pw.flow(["x"] * 7)
    with pytest.raises(ValueError, match="roles has"):
        pw.flow(["a", "b"], roles=["subject"])
    with pytest.raises(ValueError, match="need 1"):
        pw.flow(["a", "b"], links=["x", "y"])
    with pytest.raises(ValueError, match="not a step index"):
        pw.flow(["a", "b"], highlight=5)
    with pytest.raises(ValueError, match="unknown diagram role"):
        role_colour(STANDARD_STYLE, "danger")


def test_arrows_must_be_straight():
    sheet = pw.canvas(3, 2)
    with pytest.raises(ValueError, match="neither horizontal nor vertical"):
        sheet.arrow([(0, 0), (1, 1)])
    with pytest.raises(ValueError, match="at least two"):
        sheet.arrow([(0, 0)])
    sheet.arrow([(0.2, 1), (1, 1), (1, 0.4)], label="bend")
    sheet.chip((1, 1), 1)
    sheet.header("Title", "Subtitle", tag="(a)")
    assert len(sheet.axes.texts) == 4


def test_canvas_uses_size_and_style():
    sheet = pw.canvas(size="half", style="pweza")
    assert (sheet.width, sheet.height) == (3.09, 1.91) and sheet.style.name == "pweza"
    assert pw.canvas(5, 1).width == 5


def test_layout_arithmetic():
    assert characters_per_line(0.1, 8) == 4
    assert wrap_text("one two\nthree", 5, 8) == "one two\nthree"
    assert round(text_height("a\nb\nc", 10), 3) == 0.5
    width, lefts = share_row(5.0, 2, 1.0, 0.0)
    assert (width, lefts) == (2.0, [0.0, 3.0])
    with pytest.raises(ValueError, match="do not fit"):
        share_row(1.0, 4, 0.5, 0.0)


def test_diagrams_load_lazily():
    assert pw.flow is not None and pw.stack is not None and pw.canvas is not None
    code = "import sys, pweza; assert 'matplotlib' not in sys.modules"
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0  # noqa: S603


def test_layout_is_pure_data_that_needs_no_drawing_library():
    code = (
        "import sys; from pweza.diagrams import flow_layout, stack_layout, Layout;"
        "layout = flow_layout(['a', 'b', 'c'], width=6.0, icons=['house', None, 'gear']);"
        "assert isinstance(layout, Layout) and len(layout.blocks) == 3 and len(layout.links) == 2;"
        "assert layout.blocks[0].icon == 'house' and layout.blocks[1].icon is None;"
        "assert 'matplotlib' not in sys.modules"
    )
    assert subprocess.run([sys.executable, "-c", code], check=False).returncode == 0  # noqa: S603


def test_a_layout_moves_and_draws_into_an_axes_the_caller_owns():
    import matplotlib.pyplot as plt

    from pweza.diagrams import draw_layout, flow_layout

    figure, axes = plt.subplots(figsize=(8, 3))
    axes.set_xlim(0, 8)
    axes.set_ylim(0, 3)
    layout = flow_layout(["Data", "Model"], width=3.0, title="Panel")
    shifted = layout.moved(4.5, 0.5)
    assert shifted.blocks[0].box[0] == layout.blocks[0].box[0] + 4.5 and layout.blocks[0].box[0] < 1
    draw_layout(axes, STANDARD_STYLE, shifted)
    returned = pw.flow(["Data", "Model"], width=3.0, axes=axes, origin=(0.2, 0.2))
    assert returned is axes and len([patch for patch in axes.patches if isinstance(patch, FancyBboxPatch)]) == 4
    plt.close(figure)


def test_canvas_places_several_layouts():
    from pweza.diagrams import flow_layout, stack_layout

    sheet = pw.canvas(8, 3)
    sheet.place(flow_layout(["a", "b"], width=3.0))
    sheet.place(stack_layout(["x", "y"], width=2.0), origin=(5.0, 0.0))
    assert len([patch for patch in sheet.axes.patches if isinstance(patch, FancyBboxPatch)]) == 4


def test_icons_are_found_by_name_and_drawn_beside_the_label():
    from pweza.diagrams import icon, icon_names

    assert len(icon("lightning-charge-fill")) == 1 and "house-fill" in icon_names()
    with pytest.raises(KeyError, match="did you mean"):
        icon("lightning-charg-fill")
    with pytest.raises(KeyError, match="no Bootstrap icon"):
        icon("zzzzzzzz")
    figure = pw.flow(STEPS, icons=["speedometer2", "gear", "diagram-3", "graph-up"], highlight=2)
    glyphs = [
        drawn
        for drawn in figure.axes[0].texts
        if str(drawn.get_fontproperties().get_file()).endswith("bootstrap-icons.ttf")
    ]
    assert len(glyphs) == 4
    assert all(inside for _, inside in texts_inside_blocks(figure) if _ in STEPS)


def test_icon_count_must_match():
    with pytest.raises(ValueError, match="icons has 1 entries"):
        pw.flow(["a", "b"], icons=["gear"])


def test_the_title_follows_the_layout_when_it_is_moved():
    from pweza.diagrams import flow_layout

    layout = flow_layout(["a"], width=2.0, title="T")
    moved = layout.moved(4.0, 1.0)
    assert moved.origin == (4.0, 1.0) and layout.origin == (0.0, 0.0)
    sheet = pw.canvas(8, 3)
    sheet.place(layout)
    sheet.place(layout, origin=(4.0, 1.0))
    titles = [drawn for drawn in sheet.axes.texts if drawn.get_text() == "T"]
    assert [round(drawn.get_position()[0], 2) for drawn in titles] == [0.05, 4.05]


def test_words_are_never_broken_inside_a_block():
    assert wrap_text("Quantile regression forest", 0.9, 8).split("\n") == ["Quantile", "regression", "forest"]
    assert "regression" in wrap_text("regression", 0.3, 8)
