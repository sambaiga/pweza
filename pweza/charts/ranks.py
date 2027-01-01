"""The rank chart: each item's rank in each condition as a line, so that a change of order can be followed."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.charts.preparation import ChartSetup, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style

MARKER_POINTS = 3.0  # diameter in points of the hollow marker at each condition
LABEL_ROOM = 0.32  # share of the conditions' span that the item names take on the right
MANY_RANKS = 8  # above this many items the axis labels only the first rank and every fifth
CONTEXT_WASH = 0.35  # how pale the lines of the other items are: a share of white mixed into dark grey


@dataclass(frozen=True, slots=True)
class RankSpec:
    """What a rank chart draws.

    Attributes:
        conditions: The conditions in order, left to right.
        items: The items in order of their rank in the last condition.
        subject: The items drawn heavy in the subject colour.
        position: For each item, its rank in each condition.
        ticks: The ranks written on the vertical axis.
        count: The number of ranks.
    """

    conditions: list[str]
    items: list[str]
    subject: tuple[str, ...]
    position: dict[str, list[int]]
    ticks: tuple[int, ...]
    count: int


def rank_lines(
    frame: pd.DataFrame,
    condition: str,
    item: str,
    rank: str,
    *,
    subject: str | list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = "",
    ylabel: str = "Rank, 1 is best",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the rank of each item in each condition as a line, the subject heavy and the others grey.

    Use it to show that an order depends on the condition, such as a test window or a backtest: lines that cross
    are items that change places. Each item is named at the right end of its line. Compute ranks from scores with
    :func:`pweza.summaries.rank_by_condition`.

    Args:
        frame: One row for each item and condition.
        condition: Column of the conditions, in order of first appearance from left to right.
        item: Column of the items.
        rank: Column of the rank, 1 for the best, whole numbers.
        subject: The item or items to draw heavy in the subject colour; none when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; hidden by default because the conditions name themselves.
        ylabel: The vertical axis title.
        size: A size name (``"column"``, ``"two_thirds"``, ``"half"``, ``"third"``, ``"slide"`` or ``"phone"``) or
            a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If an item lacks a rank in some condition, or ``subject`` names an unknown item.
        ValueError: If there are fewer than two conditions.
    """
    check_columns(frame, {"condition": condition, "item": item, "rank": rank})
    conditions = first_seen(frame[condition])
    if len(conditions) < 2:
        raise ValueError("a rank chart needs at least two conditions")
    names = first_seen(frame[item])
    position = {name: [0] * len(conditions) for name in names}
    seen = set()
    for row in frame[[condition, item, rank]].itertuples(index=False):
        column = conditions.index(str(row[0]))
        position[str(row[1])][column] = int(row[2])
        seen.add((str(row[1]), column))
    if len(seen) != len(names) * len(conditions):
        raise UnsupportedFeatureError("every item needs a rank in every condition")
    chosen = [subject] if isinstance(subject, str) else list(subject or [])
    unknown = [name for name in chosen if name not in names]
    if unknown:
        raise UnsupportedFeatureError(f"subject {unknown} are not values of {item!r}: {names}")
    count = len(names)
    ticks = tuple(range(1, count + 1)) if count <= MANY_RANKS else (1, *range(5, count + 1, 5))
    names.sort(key=lambda name: position[name][-1])
    setup = prepare(
        frame,
        {"condition": condition, "item": item, "rank": rank},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal="",
        default_vertical=ylabel,
        size=size,
        backend=backend,
        style=style,
        kind="line",
        aspect=aspect,
    )
    spec = RankSpec(conditions, names, tuple(chosen), position, ticks, count)
    return draw_matplotlib(setup, spec) if setup.backend == "matplotlib" else draw_grammar(setup, spec)


def long_frame(spec: RankSpec) -> pd.DataFrame:
    """The ranks as one row for each item and condition, with the rank negated so that rank 1 is drawn on top.

    Args:
        spec: What to draw.

    Returns:
        A frame with ``x``, ``y`` (the negated rank), ``item`` and ``heavy``.
    """
    rows = [
        {"x": float(column), "y": -float(ranks[column]), "item": name, "heavy": name in spec.subject}
        for name, ranks in spec.position.items()
        for column in range(len(spec.conditions))
    ]
    return pd.DataFrame(rows)


def horizontal_range(spec: RankSpec) -> tuple[float, float]:
    """The horizontal limits, which leave room on the right for the names of the items.

    Args:
        spec: What to draw.

    Returns:
        The lowest and highest horizontal position.
    """
    span = len(spec.conditions) - 1
    return -0.1 * span, span * (1 + LABEL_ROOM)


def draw_grammar(setup: ChartSetup, spec: RankSpec) -> Any:
    """Build the rank chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    points = long_frame(spec)
    plot = grammar.ggplot()
    for heavy, colour, width in (
        (False, palette.wash(palette.grey_dark, CONTEXT_WASH), style.line_width),
        (True, palette.subject, style.subject_width),
    ):
        part = points[points["heavy"] == heavy]
        if part.empty:
            continue
        plot = plot + grammar.geom_line(
            grammar.aes(x="x", y="y", group="item"), data=part, color=colour, size=grammar.line_size(width)
        )
        plot = plot + grammar.geom_point(
            grammar.aes(x="x", y="y"),
            data=part,
            color=colour,
            fill=palette.background,
            shape=grammar.hollow_circle,
            size=grammar.marker_size(MARKER_POINTS),
        )
    last = len(spec.conditions) - 1
    names = points[points["x"] == last].assign(label=lambda table: table["item"])
    for heavy, colour in ((False, palette.ink), (True, palette.readable(palette.subject))):
        part = names[names["heavy"] == heavy].assign(x=last + 0.06)
        if len(part):
            plot = plot + grammar.end_label(
                grammar.aes(x="x", y="y", label="label"),
                part,
                colour,
                style.label_size,
                style.font,
                palette.background,
                align="left",
            )
    low, high = horizontal_range(spec)
    plot = plot + grammar.scale_x_continuous(
        limits=(low, high),
        breaks=list(range(len(spec.conditions))),
        labels=spec.conditions,
    )
    plot = plot + grammar.scale_y_continuous(
        limits=(-spec.count - 0.5, -0.5),
        breaks=[-rank for rank in spec.ticks],
        labels=[str(rank) for rank in spec.ticks],
    )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: RankSpec) -> Any:
    """Build the rank chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    columns = np.arange(len(spec.conditions))
    last = len(spec.conditions) - 1
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        for name in spec.items:
            heavy = name in spec.subject
            colour = palette.subject if heavy else palette.wash(palette.grey_dark, CONTEXT_WASH)
            ranks = np.array(spec.position[name], dtype=float)
            axes.plot(
                columns,
                ranks,
                color=colour,
                linewidth=(style.subject_width if heavy else style.line_width) * pyplot.LINE_WIDTH_SCALE,
                marker="o",
                markersize=MARKER_POINTS,
                markerfacecolor=palette.background,
                markeredgewidth=style.context_width,
                zorder=3 if heavy else 2,
            )
            axes.text(
                last + 0.06,
                ranks[-1],
                name,
                ha="left",
                va="center",
                fontsize=style.label_size,
                color=palette.readable(palette.subject) if heavy else palette.ink,
                path_effects=[withStroke(linewidth=2.0, foreground=palette.background)],
            )
        low, high = horizontal_range(spec)
        axes.set_xlim(low, high)
        axes.set_xticks(columns, spec.conditions)
        axes.set_ylim(spec.count + 0.5, 0.5)
        axes.set_yticks(list(spec.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
