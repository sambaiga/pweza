"""Diagrams that explain a forecasting idea: ``tree``, ``information``, ``strategy`` and ``chain``."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.chains import Site, chain_layout
from pweza.diagrams.hierarchies import Node, tree_layout
from pweza.diagrams.origins import DEFAULT_SHARES, information_layout
from pweza.diagrams.rendering import render
from pweza.diagrams.strategies import strategies_layout
from pweza.diagrams.trajectories import strategy_sketch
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


def information(
    history: tuple[str, str],
    known: tuple[str, str],
    unknown: tuple[str, str],
    *,
    origin_name: str = "Forecast origin",
    shares: tuple[float, float, float] = DEFAULT_SHARES,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw what is known, what is planned and what is unknown at the moment a forecast is made.

    Args:
        history: ``(name, note)`` of the segment before the origin.
        known: ``(name, note)`` of the known future after the origin.
        unknown: ``(name, note)`` of the segment that is forecast.
        origin_name: Name written above the dashed line at the origin.
        shares: Share of the width of each segment; they must sum to one.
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
        ValueError: If the shares do not sum to one or a name or note does not fit its segment.

    Examples:
        >>> type(information(("Past", "Load"), ("Planned", "Calendar"), ("Unknown", "Load"))).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = information_layout(
        history, known, unknown, width=wide, origin=origin_name, shares=shares, title=title, subtitle=subtitle
    )
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)


def strategy(
    kind: str,
    *,
    horizons: int = 3,
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw how a forecast several steps ahead is produced, with one model for each horizon or one model reused.

    Args:
        kind: ``"direct"`` or ``"recursive"``.
        horizons: Number of steps ahead drawn, two to five.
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
        ValueError: If the kind is unknown, the number of horizons is outside two to five, or a label does not fit.

    Examples:
        >>> type(strategy("recursive")).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = strategies_layout(kind, horizons=horizons, width=wide, title=title, subtitle=subtitle)
    return render(
        layout, style=style, axes=axes, origin=origin, scale=scale, sketches=[strategy_sketch(kind, horizons)]
    )


def chain(
    sites: Sequence[Site],
    *,
    goods: str = "goods",
    orders: str = "orders",
    lead: str = "",
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw a chain of sites with goods moving forward and orders moving back, each order a demand to forecast.

    Args:
        sites: The sites from the source of the goods to the customer, two to six.
        goods: Name of the flow from left to right.
        orders: Name of the flow from right to left.
        lead: Word written under each goods arrow, for example ``"lead time"``.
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
        ValueError: If the number of sites is not between two and six, or a name or demand does not fit.

    Examples:
        >>> type(chain([Site("Factory", "building-gear"), Site("Shop", "shop", "Sales", "units")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = chain_layout(sites, width=wide, goods=goods, orders=orders, lead=lead, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
