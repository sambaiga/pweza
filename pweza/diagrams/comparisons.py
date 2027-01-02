"""Diagrams that set ideas side by side or inside each other: ``contrast``, ``lanes`` and ``nested``."""

from collections.abc import Mapping, Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.components import Layout
from pweza.diagrams.containment import nested_layout
from pweza.diagrams.intersections import overlap_layout
from pweza.diagrams.pathways import Lane, lanes_layout
from pweza.diagrams.rendering import Sketch, render
from pweza.diagrams.sidebyside import contrast_layout
from pweza.sizes import figure_size
from pweza.style import Style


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


def overlap(
    sets: Sequence[str],
    counts: Mapping[tuple[str, ...], int],
    *,
    title: str | None = None,
    subtitle: str = "",
    width: float = 3.5,
    axes: Axes | None = None,
    origin: tuple[float, float] = (0.0, 0.0),
    scale: float = 1.0,
    style: str | Style | None = None,
) -> Figure | Axes:
    """Draw two or three sets as overlapping circles, with the count of each region written in it.

    The circles are the same size whatever the counts, so the areas are not proportional to them; read the counts.

    Args:
        sets: The names of two or three sets.
        counts: The count of each region, keyed by the names of the sets it belongs to, such as ``("a",)`` for the
            members of ``a`` alone and ``("a", "b")`` for those in both; a region that is left out counts zero.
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
        ValueError: If there are not two or three different sets, a key of ``counts`` is not a region of them, or a
            count is negative, or a name does not fit beside its circle.

    Examples:
        >>> type(overlap(["a", "b"], {("a",): 5, ("b",): 3, ("a", "b"): 2})).__name__
        'Figure'
    """
    layout = overlap_layout(sets, counts, width=width, title=title, subtitle=subtitle)
    return render(layout, style=style, axes=axes, origin=origin, scale=scale)
