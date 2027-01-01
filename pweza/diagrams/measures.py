"""Diagrams of a quantity over time or against a limit: ``timeline`` and ``gauge``."""

from collections.abc import Sequence

from matplotlib.axes import Axes
from matplotlib.figure import Figure

from pweza.diagrams.dials import gauge_layout
from pweza.diagrams.rendering import render
from pweza.diagrams.schedules import Bar, Milestone, timeline_layout
from pweza.sizes import figure_size
from pweza.style import Style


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
