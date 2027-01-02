"""Diagrams that read in order: ``flow``, ``stack``, ``procedure``, ``flowchart``, ``routes`` and ``checklist``."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.arrange import ARROW_GAP, flow_layout, stack_layout
from pweza.diagrams.checklists import checklist_layout
from pweza.diagrams.procedures import Stage, Step, flowchart_layout, procedure_layout
from pweza.diagrams.rendering import Sketch, render
from pweza.diagrams.routing import routes_layout
from pweza.sizes import figure_size
from pweza.style import Style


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


def routes(
    sources: Sequence[str],
    hub: str,
    targets: Sequence[str],
    *,
    hub_role: str = "highlight",
    source_roles: Sequence[str] | None = None,
    target_roles: Sequence[str] | None = None,
    source_links: Sequence[str] | None = None,
    target_links: Sequence[str] | None = None,
    gap: float = ARROW_GAP,
    title: str | None = None,
    subtitle: str = "",
    width: float = 6.0,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw sources feeding one hub that feeds targets: inputs to a shared model, a hub and its spokes.

    The hub is a tall block in the middle, so every arrow is a straight horizontal line. Label the arrows with
    ``source_links`` and ``target_links`` to show a weight or a quantity on each spoke.

    Args:
        sources: Labels of the blocks that feed the hub, top first, at most four.
        hub: Label of the hub block.
        targets: Labels of the blocks that the hub feeds, top first, at most four.
        hub_role: Colour role of the hub.
        source_roles: A role for each source.
        target_roles: A role for each target.
        source_links: A short label for each arrow into the hub.
        target_links: A short label for each arrow out of the hub.
        gap: Space between a column and the hub, where the arrows run, inches.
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
        ValueError: If a side has no blocks or too many, a length does not match, or the blocks are too narrow.

    Examples:
        >>> type(routes(["Meter"], "Model", ["Forecast", "Interval"])).__name__
        'Figure'
    """
    layout = routes_layout(
        sources,
        hub,
        targets,
        width=width,
        hub_role=hub_role,
        source_roles=source_roles,
        target_roles=target_roles,
        source_links=source_links,
        target_links=target_links,
        gap=gap,
        title=title,
        subtitle=subtitle,
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def checklist(
    items: Sequence[str],
    passed: Sequence[bool],
    *,
    title: str | None = None,
    subtitle: str = "",
    width: float = 2.6,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a list of items, each with a tick when it holds and a muted cross when it does not.

    Draw one checklist for each situation and lay them side by side to show which options apply to which.

    Args:
        items: Text of each row, top first, at most eight.
        passed: Whether each item holds.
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
        ValueError: If there are no items or too many, or ``passed`` has another length.

    Examples:
        >>> type(checklist(["Storage", "No action"], [True, False])).__name__
        'Figure'
    """
    layout = checklist_layout(items, passed, width=width, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
