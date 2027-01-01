"""Diagrams that explain a forecasting idea: ``tree``, ``information``, ``strategy``, ``chain`` and ``horizons``."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.chains import Site, chain_layout
from pweza.diagrams.hierarchies import Node, tree_layout
from pweza.diagrams.inputs import information_sketch
from pweza.diagrams.origins import Input, information_layout
from pweza.diagrams.rendering import render
from pweza.diagrams.strategies import strategies_layout
from pweza.diagrams.terms import Term, horizons_layout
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
    inputs: Sequence[Input],
    *,
    window: str = "Look-back window $W$",
    horizon: str = "Horizon $H$",
    origin_name: str = "Origin $t$",
    title: str | None = None,
    subtitle: str = "",
    size: str = "column",
    width: float | None = None,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw what each kind of input of a model makes available at the moment a forecast is made.

    Args:
        inputs: The kinds of input from the top, two to five, each with what is available before and after the origin.
        window: Name of the span before the origin.
        horizon: Name of the span after the origin.
        origin_name: Name of the origin.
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
        ValueError: If the number of inputs is outside two to five or a state is not known.

    Examples:
        >>> kinds = [Input("History", "load", "graph-up"), Input("Calendar", "known", "calendar3", after="seen")]
        >>> type(information(kinds)).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = information_layout(inputs, width=wide, title=title, subtitle=subtitle)
    sketch = information_sketch(inputs, window, horizon, origin_name)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale, sketches=[sketch])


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


def horizons(
    terms: Sequence[Term],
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
    """Draw forecast horizons along a line of time, each with the decision it serves.

    Args:
        terms: The horizons from the shortest, two to five.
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
        ValueError: If the number of terms is outside two to five or a word does not fit its column.

    Examples:
        >>> type(horizons([Term("Short", "Weeks", "truck"), Term("Long", "Years", "building")])).__name__
        'Figure'
    """
    wide = figure_size(size)[0] if width is None else width
    layout = horizons_layout(terms, width=wide, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
