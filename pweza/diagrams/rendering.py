"""Drawing of a finished layout on a new figure or on an axes the caller owns, shared by every diagram builder."""

from collections.abc import Callable, Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.components import Box, Layout
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.sheet import Canvas, canvas
from pweza.settings import current_style
from pweza.style import Style, preset

type Sketch = Callable[[Canvas, Box], None]


def render(
    layout: Layout,
    *,
    style: str | Style | None,
    axes: Axes | None,
    origin: tuple[float, float],
    scale: float,
    sketches: Sequence[Sketch | None] = (),
) -> Figure | Axes:
    """Draw a layout on a new figure, or onto an axes the caller owns, then fill its regions.

    Args:
        layout: What to draw.
        style: A style or preset name; the current style when ``None``.
        axes: Draw here, in the axes' units from ``origin``, instead of on a new figure.
        origin: Lower left corner of the diagram on the axes, in axes units; used only with ``axes``.
        scale: Axes units in one inch; used only with ``axes``.
        sketches: One function for each region of the layout, in order, or ``None`` to leave a region empty. Each is
            called with a canvas on the same axes and the region's box in the axes' units.

    Returns:
        The axes when one was given, otherwise the new figure.

    Raises:
        ValueError: If more sketches are given than the layout has regions.
    """
    look = current_style() if style is None else preset(style) if isinstance(style, str) else style
    if len(sketches) > len(layout.regions):
        raise ValueError(f"{len(sketches)} sketches were given but the diagram has {len(layout.regions)} regions")
    if axes is not None:
        placed = layout.scaled(scale).moved(*origin)
        draw_layout(axes, look, placed, scale=scale)
        sheet = Canvas(axes.figure, axes, look, axes.get_xlim()[1], axes.get_ylim()[1], scale)  # ty: ignore[invalid-argument-type] - a subfigure's parent is a figure
        target: Figure | Axes = axes
    else:
        sheet = canvas(layout.width, layout.height, style=look)
        placed = layout
        draw_layout(sheet.axes, look, placed)
        target = sheet.figure
    for region, sketch in zip(placed.regions, sketches, strict=False):
        if sketch is not None:
            sketch(sheet, region.box)
    return target
