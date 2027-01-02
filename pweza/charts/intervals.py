"""The interval chart: an estimate and its interval for each category, with the groups of a category side by side."""

from collections.abc import Sequence
from dataclasses import dataclass
import math
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, legend_rows, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style

ROW_HEIGHT = 0.3  # inches of plotting area for each category
GROUP_HEIGHT = 0.13  # inches of plotting area for each extra group in a category
MINIMUM_HEIGHT = 1.2  # inches
DODGE = 0.24  # the vertical distance between the groups of a category, in rows
MARKER_POINTS = 4.0  # the diameter in points of an estimate's marker
HOLLOW_SHARE = 0.8  # the diameter of a hollow marker as a share of a filled one, which its outline makes look larger
MARKER_EDGE = 0.8  # points


@dataclass(frozen=True, slots=True)
class IntervalSpec:
    """What an interval chart draws.

    Attributes:
        rows: The category names, first on top.
        names: The group names in order of first appearance, the subject first; one empty name without groups.
        colours: One colour for each group.
        hollow: The groups drawn with a hollow marker.
        reference: Height of the dotted reference line, or ``None``.
        legend: Whether the legend row is drawn.
    """

    rows: list[str]
    names: list[str]
    colours: list[str]
    hollow: tuple[str, ...]
    reference: float | None
    legend: bool


def intervals(
    frame: pd.DataFrame,
    label: str,
    estimate: str,
    low: str,
    high: str,
    *,
    by: str | None = None,
    hollow: Sequence[str] = (),
    reference: float | None = None,
    colours: Sequence[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw an estimate and its interval for each category, with the groups of a category side by side.

    Each category is a row named on the left. With ``by``, the groups of a row sit one under the other at a small
    distance, each in its own colour, so that two methods, two years or two conditions are compared within a category.
    A group in ``hollow`` is drawn with a hollow marker, which separates a group from the others in a greyscale print
    and names a reference or an earlier condition. Unlike :func:`pweza.forest`, the colour names the group, not the
    side of a reference.

    Args:
        frame: One row for each estimate, category and group.
        label: Column naming the categories; they are drawn in order of first appearance.
        estimate: Column of the estimates.
        low: Column of the lower ends of the intervals.
        high: Column of the upper ends of the intervals.
        by: Column naming the groups; at most four. One group, no legend, when omitted.
        hollow: Values of ``by`` drawn with a hollow marker.
        reference: Height of a dotted vertical reference line, such as a target or zero; none when omitted.
        colours: Hex colours in order of first appearance of the groups; the palette categories when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` hides it, the capitalised estimate column by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the rows and groups when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If an interval has ``low`` above ``high``, ``hollow`` names a value that is not a
            group, or there are more than four groups.
    """
    check_columns(frame, {"label": label, "estimate": estimate, "low": low, "high": high, "by": by})
    if (frame[low] > frame[high]).any():
        raise UnsupportedFeatureError(f"an interval has {low!r} above {high!r}")
    names = first_seen(frame[by]) if by else [""]
    if len(names) > 4 or not set(hollow) <= set(names):
        raise UnsupportedFeatureError("give at most four groups, and name only groups in hollow")
    rows = first_seen(frame[label])
    setup = prepare(
        frame,
        {"label": label, "estimate": estimate, "low": low, "high": high, "by": by},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel="",
        default_horizontal=estimate.replace("_", " ").capitalize(),
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        legend=bool(by),
        plot_height=None if aspect else max(len(rows) * (ROW_HEIGHT + GROUP_HEIGHT * (len(names) - 1)), MINIMUM_HEIGHT),
        row_names=[str(row) for row in rows],
    )
    chosen = list(colours) if colours else list(setup.style.palette.categories(len(names)))
    spec = IntervalSpec([str(row) for row in rows], names, chosen, tuple(hollow), reference, bool(by))
    placed = place(frame, label, by, spec)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, placed, spec, (estimate, low, high))


def place(frame: pd.DataFrame, label: str, by: str | None, spec: IntervalSpec) -> pd.DataFrame:
    """Give every estimate its height: its row, moved by the position of its group within the row.

    Args:
        frame: The data.
        label: Column naming the categories.
        by: Column naming the groups, or ``None``.
        spec: What to draw.

    Returns:
        A copy with ``height`` (the first row at the top) and ``group`` (the group name as text).
    """
    count = len(spec.rows)
    row = frame[label].astype(str).map({name: count - 1 - index for index, name in enumerate(spec.rows)})
    group = frame[by].astype(str) if by else pd.Series([""] * len(frame), index=frame.index)
    slot = group.map({name: index for index, name in enumerate(spec.names)})
    offset = ((len(spec.names) - 1) / 2 - slot) * DODGE
    return frame.assign(height=row + offset, group=group)


def horizontal_limits(placed: pd.DataFrame, spec: IntervalSpec, columns: tuple[str, str, str]) -> tuple[float, ...]:
    """The round limits and ticks that hold every interval and the reference line.

    Args:
        placed: The data with heights.
        spec: What to draw.
        columns: The estimate, low and high columns.

    Returns:
        The lower limit, the upper limit and the ticks.
    """
    _, low, high = columns
    edges = [float(placed[low].min()), float(placed[high].max())]
    if spec.reference is not None:
        edges.append(spec.reference)
    limits = nice_limits(edges)
    return (limits.bottom, limits.top, *limits.ticks)


def draw_grammar(setup: ChartSetup, placed: pd.DataFrame, spec: IntervalSpec, columns: tuple[str, str, str]) -> Any:
    """Build the interval chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        placed: The data with heights.
        spec: What to draw.
        columns: The estimate, low and high columns.

    Returns:
        The finished plot.
    """
    estimate, low, high = columns
    grammar = Grammar(setup.backend)
    style = setup.style
    limits = horizontal_limits(placed, spec, columns)
    plot = grammar.ggplot()
    if spec.reference is not None:
        plot = plot + grammar.geom_vline(
            xintercept=spec.reference,
            color=style.palette.ink,
            linetype="dotted",
            size=grammar.line_size(style.context_width * 1.2),
        )
    plot = plot + grammar.geom_segment(
        grammar.aes(x=low, xend=high, y="height", yend="height", color="group"),
        data=placed,
        size=grammar.line_size(style.second_width),
    )
    filled = placed[~placed["group"].isin(spec.hollow)]
    opened = placed[placed["group"].isin(spec.hollow)]
    mapping = grammar.aes(x=estimate, y="height", color="group")
    if len(filled):
        plot = plot + grammar.geom_point(mapping, data=filled, size=grammar.marker_size(MARKER_POINTS))
    if len(opened):
        plot = plot + grammar.geom_point(
            mapping,
            data=opened,
            shape=grammar.hollow_circle,
            fill=style.palette.background,
            size=grammar.marker_size(MARKER_POINTS * HOLLOW_SHARE),
            stroke=MARKER_EDGE,
        )
    plot = plot + grammar.scale_color_manual(values=spec.colours, limits=spec.names, labels=capitalised(spec.names))
    plot = plot + grammar.scale_x_continuous(limits=limits[:2], breaks=list(limits[2:]))
    plot = plot + grammar.scale_y_continuous(
        limits=(-0.6, len(spec.rows) - 0.4),
        breaks=list(range(len(spec.rows) - 1, -1, -1)),
        labels=capitalised(spec.rows),
    )
    rows = legend_rows(capitalised(spec.names), setup.width)
    if spec.legend and rows > 1:
        plot = plot + grammar.guides(color=grammar.guide_legend(nrow=rows))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=spec.legend)


def draw_matplotlib(setup: ChartSetup, placed: pd.DataFrame, spec: IntervalSpec, columns: tuple[str, str, str]) -> Any:
    """Build the interval chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        placed: The data with heights.
        spec: What to draw.
        columns: The estimate, low and high columns.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    estimate, low, high = columns
    style = setup.style
    palette = style.palette
    limits = horizontal_limits(placed, spec, columns)
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        if spec.reference is not None:
            axes.axvline(
                spec.reference, color=palette.ink, linestyle=":", linewidth=style.context_width * 1.2, zorder=1
            )
        for name, colour in zip(spec.names, spec.colours, strict=True):
            part = placed[placed["group"] == name]
            axes.hlines(part["height"], part[low], part[high], colors=colour, linewidth=style.second_width, zorder=2)
            axes.scatter(
                part[estimate],
                part["height"],
                s=(MARKER_POINTS * (HOLLOW_SHARE if name in spec.hollow else 1.0)) ** 2,
                facecolors=palette.background if name in spec.hollow else colour,
                edgecolors=colour,
                linewidths=MARKER_EDGE,
                label=capitalised([name])[0] if name else None,
                zorder=3,
            )
        axes.set_xlim(limits[0], limits[1])
        axes.set_xticks(list(limits[2:]))
        axes.set_ylim(-0.6, len(spec.rows) - 0.4)
        axes.set_yticks(np.arange(len(spec.rows) - 1, -1, -1), capitalised(spec.rows))
        pyplot.apply_titles(axes, setup.titles, style)
        if spec.legend:
            rows = legend_rows(capitalised(spec.names), setup.width)
            pyplot.legend_below(axes, math.ceil(len(spec.names) / rows))
    return figure
