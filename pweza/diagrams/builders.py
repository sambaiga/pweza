"""Block-diagram builders: ``flow`` and ``stack`` lay a diagram out and draw it.

The pure layout is in :mod:`pweza.diagrams.arrange`. These functions draw a layout on a new figure, or onto an axes
the caller already owns, which is how another library places a diagram inside its own figure.
"""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.arrange import flow_layout, stack_layout
from pweza.diagrams.components import Layout
from pweza.diagrams.shapes import draw_layout
from pweza.diagrams.sheet import canvas
from pweza.settings import current_style
from pweza.sizes import figure_size
from pweza.style import Style, preset


def render(
    layout: Layout, *, style: str | Style | None, axes: Axes | None, origin: tuple[float, float], scale: float
) -> Figure | Axes:
    """Draw a layout on a new figure, or onto an axes the caller owns.

    Args:
        layout: What to draw.
        style: A style or preset name; the current style when ``None``.
        axes: Draw here, in inches from ``origin``, instead of on a new figure.
        origin: Lower left corner of the diagram on the axes, in axes units; used only with ``axes``.
        scale: Axes units in one inch; used only with ``axes``.

    Returns:
        The axes when one was given, otherwise the new figure.
    """
    look = current_style() if style is None else preset(style) if isinstance(style, str) else style
    if axes is not None:
        draw_layout(axes, look, layout.scaled(scale).moved(*origin), scale=scale)
        return axes
    sheet = canvas(layout.width, layout.height, style=look)
    draw_layout(sheet.axes, look, layout)
    return sheet.figure


def flow(
    steps: Sequence[str],
    *,
    highlight: int | None = None,
    roles: Sequence[str] | None = None,
    links: Sequence[str] | None = None,
    icons: Sequence[str | None] | None = None,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw steps as blocks from left to right, joined by arrows.

    One block may be the highlight, the one step the reader should notice; the others are the subject colour
    unless ``roles`` says otherwise. Pass ``axes`` to draw inside a figure you already have, for example one panel
    of a larger figure; the axes must measure its data in inches, as ``pweza.canvas`` does.

    Args:
        steps: Labels of the blocks, at most six; long labels wrap.
        highlight: Index of the block drawn in the highlight colour.
        roles: A role for each block: ``"subject"``, ``"highlight"``, ``"support"`` or ``"grey"``.
        links: A short label for each of the arrows between blocks.
        icons: A Bootstrap icon name for each block, or ``None`` for a block without one.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        size: A named figure size that sets the width when ``width`` is ``None``.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch, for example 25.4 when the axes is in millimetres.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If a count, length or index does not match, or the blocks do not fit.

    Examples:
        >>> figure = flow(["Data", "Features", "Model", "Forecast"], highlight=2, title="Pipeline")
        >>> type(figure).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = flow_layout(
        steps, width=wide, highlight=highlight, roles=roles, links=links, icons=icons, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def stack(
    layers: Sequence[str],
    *,
    highlight: int | None = None,
    roles: Sequence[str] | None = None,
    links: Sequence[str] | None = None,
    icons: Sequence[str | None] | None = None,
    title: str | None = None,
    subtitle: str = "",
    width: float = 3.0,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw layers as blocks from top to bottom, joined by arrows that point down.

    Args:
        layers: Labels of the blocks, at most six, first at the top.
        highlight: Index of the block drawn in the highlight colour.
        roles: A role for each block.
        links: A short label for each of the arrows between blocks.
        icons: A Bootstrap icon name for each block, or ``None`` for a block without one.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch, for example 25.4 when the axes is in millimetres.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If a count, length or index does not match.

    Examples:
        >>> type(stack(["Application", "Library", "Engine"])).__name__
        'Figure'
    """
    layout = stack_layout(
        layers, width=width, highlight=highlight, roles=roles, links=links, icons=icons, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
