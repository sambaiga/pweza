"""Block-diagram builders: ``flow`` and ``stack`` lay a diagram out and draw it.

The pure layout is in :mod:`pweza.diagrams.arrange`. These functions draw a layout on a new figure, or onto an axes
the caller already owns, which is how another library places a diagram inside its own figure.
"""

from collections.abc import Callable, Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.arrange import ARROW_GAP, flow_layout, stack_layout
from pweza.diagrams.components import Box, Layout
from pweza.diagrams.procedures import Stage, Step, flowchart_layout, procedure_layout
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.sheet import Canvas, canvas
from pweza.diagrams.sidebyside import contrast_layout
from pweza.settings import current_style
from pweza.sizes import figure_size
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


def flow(
    steps: Sequence[str],
    *,
    highlight: int | None = None,
    roles: Sequence[str] | None = None,
    links: Sequence[str] | None = None,
    icons: Sequence[str | None] | None = None,
    gap: float = ARROW_GAP,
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
        gap: Space between neighbouring blocks, where an arrow crosses, inches.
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
        steps,
        width=wide,
        highlight=highlight,
        roles=roles,
        links=links,
        icons=icons,
        gap=gap,
        title=title,
        subtitle=subtitle,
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


def procedure(
    steps: Sequence[Step],
    *,
    sketches: Sequence[Sketch | None] = (),
    groups: Sequence[tuple[str, int, int]] = (),
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw steps as cards in a row, each with an icon, a number, an optional sketch, a title and a caption.

    Args:
        steps: The steps, at most six.
        sketches: For each step with ``sketch=True``, in order, a function ``sketch(canvas, box)`` that draws into the
            box, for example with ``canvas.plot_area(box)``.
        groups: ``(label, first step, last step)`` of each run of steps to name.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        size: A named figure size that sets the width when ``width`` is ``None``.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If a count or index does not match, the cards do not fit, or there are too many sketches.

    Examples:
        >>> steps = [Step("database", "Collect", "Gather the readings."), Step("gear", "Fit", "Fit the model.")]
        >>> type(procedure(steps, title="Procedure")).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = procedure_layout(steps, width=wide, groups=groups, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=sketches)


def flowchart(
    stages: Sequence[Stage],
    *,
    exits: dict[int, tuple[str, str]] | None = None,
    groups: Sequence[tuple[int, int, str]] = (),
    breaks: Sequence[int] = (),
    branches: bool = False,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a procedure as a spine of stages going down, each with a card on the right.

    Args:
        stages: The stages, in order from the top.
        exits: For a stage that is a question, the two lines of the terminal box its No branch leads to.
        groups: ``(first stage, last stage, name)`` of each dashed group.
        breaks: Indices of stages preceded by an extra gap.
        branches: Whether every stage but the last is a question.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        size: A named figure size that sets the width when ``width`` is ``None``.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If a stage kind is unknown or a group or exit names a missing stage.

    Examples:
        >>> stage = Stage("Measure", "speedometer2", "work", "Load", "Read the meter.")
        >>> type(flowchart([stage], title="Flow")).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = flowchart_layout(
        stages, width=wide, exits=exits, groups=groups, breaks=breaks, branches=branches, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def contrast(
    left: Layout,
    right: Layout,
    *,
    headings: tuple[str, str],
    verdicts: tuple[str, str] | None = None,
    tones: tuple[str, str] = ("muted", "subject"),
    gap: float = 0.5,
    sketches: Sequence[Sketch | None] = (),
    title: str | None = None,
    subtitle: str = "",
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw two layouts side by side as a contrast, with a heading over each and a verdict under each.

    Args:
        left: The first layout, for example from ``flow_layout`` or ``procedure_layout``.
        right: The second layout.
        headings: A heading for each side.
        verdicts: One line under each side, or ``None``.
        tones: The tone of each side's heading and verdict.
        gap: Space between the two sides, inches.
        sketches: Functions for the regions of both layouts, left first, as for ``procedure``.
        title: Heading of the whole diagram.
        subtitle: One line under the heading.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Examples:
        >>> from pweza.diagrams.arrange import flow_layout
        >>> sides = (flow_layout(["a", "b"], width=2.5), flow_layout(["a", "c", "b"], width=3.0))
        >>> type(contrast(*sides, headings=("Before", "After"))).__name__
        'Figure'
    """
    layout = contrast_layout(
        left, right, headings=headings, verdicts=verdicts, tones=tones, gap=gap, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=sketches)
