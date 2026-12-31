"""Block-diagram builders: ``flow`` and ``stack`` lay a diagram out and draw it.

The pure layout is in :mod:`pweza.diagrams.arrange`. These functions draw a layout on a new figure, or onto an axes
the caller already owns, which is how another library places a diagram inside its own figure.
"""

from collections.abc import Callable, Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.arrange import ARROW_GAP, flow_layout, stack_layout
from pweza.diagrams.components import Box, Layout
from pweza.diagrams.containment import nested_layout
from pweza.diagrams.dials import gauge_layout
from pweza.diagrams.pathways import Lane, lanes_layout
from pweza.diagrams.procedures import Stage, Step, flowchart_layout, procedure_layout
from pweza.diagrams.scene import draw_layout
from pweza.diagrams.schedules import Bar, Milestone, timeline_layout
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


def lanes(
    lanes: Sequence[Lane],
    *,
    headings: tuple[str, str, str] | None = None,
    conditions_title: str = "",
    conditions: Sequence[str] = (),
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw lanes that route from a present practice to a changed one, with who takes the decision.

    Args:
        lanes: The lanes, at most six.
        headings: A heading for each of the three columns, or ``None``.
        conditions_title: Title of the strip of conditions under the lanes.
        conditions: One short text for each condition.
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
        ValueError: If there are no lanes or too many, or a word does not fit its column.

    Examples:
        >>> lane = Lane("Water", "droplet-fill", "Set by habit.", "Set by a forecast.", "Association")
        >>> type(lanes([lane], headings=("Today", "Change", "Who"))).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = lanes_layout(
        lanes,
        width=wide,
        headings=headings,
        conditions_title=conditions_title,
        conditions=conditions,
        title=title,
        subtitle=subtitle,
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def timeline(
    bars: Sequence[Bar],
    milestones: Sequence[Milestone] = (),
    *,
    spans: int = 4,
    per_span: int = 4,
    span_name: str = "Year",
    milestones_name: str = "Evidence",
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw bars over time with milestones on a line below them.

    Args:
        bars: The bars, from the top.
        milestones: The milestones.
        spans: Number of spans, for example years.
        per_span: Periods in each span, for example quarters.
        span_name: Word before each span's number.
        milestones_name: Name of the milestone line.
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
        ValueError: If a bar or milestone lies outside the time axis.

    Examples:
        >>> type(timeline([Bar("Build", 0, 3)], [Milestone(3.0, "Done")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = timeline_layout(
        bars,
        milestones,
        width=wide,
        spans=spans,
        per_span=per_span,
        span_name=span_name,
        milestones_name=milestones_name,
        title=title,
        subtitle=subtitle,
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def nested(
    levels: Sequence[str],
    *,
    overlap: tuple[str, str] | None = None,
    title: str | None = None,
    subtitle: str = "",
    width: float = 3.5,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw sets as circles inside one another, with an optional set that overlaps the outermost.

    Args:
        levels: The names of the sets from the outermost to the innermost, two to five.
        overlap: ``(name, note)`` of a set that overlaps the outermost one, or ``None``.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If the number of levels is not between two and five, or a name does not fit its circle.

    Examples:
        >>> type(nested(["Artificial intelligence", "Machine learning", "Deep learning"])).__name__
        'Figure'
    """
    layout = nested_layout(levels, width=width, overlap=overlap, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def gauge(
    value: float,
    *,
    limit: float,
    span: tuple[float, float],
    band: tuple[float, float] | None = None,
    label: str = "",
    role: str = "subject",
    title: str | None = None,
    subtitle: str = "",
    width: float = 1.8,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a half-circle dial with a limit, a marked range and a needle at a value.

    Args:
        value: The reading the needle points at.
        limit: The value where the scale changes, inside the span.
        span: The lowest and highest values of the scale.
        band: A range inside the scale to mark, or ``None``.
        label: Text under the dial.
        role: Colour role of the needle and the band.
        title: Heading of the diagram.
        subtitle: One line under the heading.
        width: Width of the diagram in inches.
        axes: An existing axes to draw onto instead of a new figure.
        origin: Lower left corner of the diagram on ``axes``, in the axes' units.
        scale: Axes units in one inch.
        style: A style or preset name; the current style when ``None``.

    Returns:
        The axes when ``axes`` was given, otherwise a matplotlib figure not registered with pyplot.

    Raises:
        ValueError: If the span is empty, or the limit or band lies outside it.

    Examples:
        >>> type(gauge(1.06, limit=1.10, span=(1.0, 1.14), label="1.06 per unit")).__name__
        'Figure'
    """
    layout = gauge_layout(
        value, limit=limit, span=span, width=width, band=band, label=label, role=role, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
