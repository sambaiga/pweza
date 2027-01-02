"""Structure and process diagrams: ``tree``, ``chain``, ``cutoff``, ``rollout`` and ``progression``."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.chains import Station, chain_layout
from pweza.diagrams.cutoffs import Track, cutoff_layout
from pweza.diagrams.hierarchies import Node, tree_layout
from pweza.diagrams.networks import Tap, network_layout
from pweza.diagrams.progressions import Waypoint, progression_layout
from pweza.diagrams.rendering import render
from pweza.diagrams.rollouts import rollout_layout
from pweza.diagrams.tracks import cutoff_sketch
from pweza.diagrams.trajectories import rollout_sketch
from pweza.sizes import figure_size
from pweza.style import Style


def tree(
    root: Node,
    *,
    levels: Sequence[str] = (),
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a hierarchy, each parent centred over its children, as a tree of blocks.

    Args:
        root: The top node, with its children below it.
        levels: The name of each level from the top, written at the left.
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
        ValueError: If the tree has too many leaves or levels, the names of the levels do not match the depth, or
            a name does not fit its block.

    Examples:
        >>> type(tree(Node("Total", (Node("North"), Node("South"))))).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = tree_layout(root, width=wide, levels=levels, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def cutoff(
    tracks: Sequence[Track],
    *,
    before: str = "Past",
    after: str = "Future",
    cut: str = "Now",
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw which of several tracks are known before and after a cut in time, one lane for each track.

    Args:
        tracks: The tracks from the top, two to five, each with what is known before and after the cut.
        before: Name of the span before the cut.
        after: Name of the span after the cut.
        cut: Name of the cut.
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
        ValueError: If the number of tracks is outside two to five or a state is not known.

    Examples:
        >>> kinds = [Track("History", "load", "graph-up"), Track("Calendar", "known", "calendar3", after="known")]
        >>> type(cutoff(kinds)).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = cutoff_layout(tracks, width=wide, title=title, subtitle=subtitle)
    sketch = cutoff_sketch(tracks, before, after, cut)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=[sketch])


def rollout(
    kind: str,
    *,
    steps: int = 3,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a series followed by predictions of several steps made from a cut, one model for each step or one reused.

    Args:
        kind: ``"direct"`` (one model for each step, every one starting at the cut) or ``"recursive"`` (one model
            whose prediction feeds the next step).
        steps: Number of steps drawn, two to five.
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
        ValueError: If the kind is unknown, the number of steps is outside two to five, or a label does not fit.

    Examples:
        >>> type(rollout("recursive")).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = rollout_layout(kind, steps=steps, width=wide, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=[rollout_sketch(kind, steps)])


def chain(
    stations: Sequence[Station],
    *,
    goods: str = "goods",
    orders: str = "orders",
    lead: str = "",
    goods_icon: str | None = None,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a chain of stations on a ground line, with a flow moving forward and a flow moving back.

    Args:
        stations: The stations from the source to the end, two to six.
        goods: Name of the flow from left to right.
        orders: Name of the flow from right to left.
        lead: Word written between the stations, for example ``"lead time"``.
        goods_icon: Name of a Bootstrap icon drawn over each forward arrow, such as ``"truck"``.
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
        ValueError: If the number of stations is not between two and six, or a name or quantity does not fit.

    Examples:
        >>> type(chain([Station("Factory", "building-gear"), Station("Shop", "shop", "Sales", "units")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = chain_layout(
        stations,
        width=wide,
        goods=goods,
        orders=orders,
        lead=lead,
        goods_icon=goods_icon,
        title=title,
        subtitle=subtitle,
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def progression(
    waypoints: Sequence[Waypoint],
    *,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw waypoints along a line that ends in an arrow, each with a name and a note.

    Args:
        waypoints: The waypoints in order, two to five.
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
        ValueError: If the number of waypoints is outside two to five or a word does not fit its column.

    Examples:
        >>> type(progression([Waypoint("Short", "Weeks", "truck"), Waypoint("Long", "Years", "building")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = progression_layout(waypoints, width=wide, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def network(
    source: Tap,
    taps: Sequence[Tap],
    *,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a trunk line fed by a source, with things tapped off it and a quantity over each.

    Args:
        source: What feeds the trunk, at the left; its ``picture`` should be ``"transformer"``.
        taps: What is tapped off the trunk, from left to right, one to six.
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
        ValueError: If the number of taps is not between one and six, a pictogram is not known, or a label does not fit.

    Examples:
        >>> type(network(Tap(picture="transformer"), [Tap("Houses", "house", "Demand", "kW")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = network_layout(source, taps, width=wide, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
