"""The ranking chart: a value for each category as a thin bar on a pale track, with the values in a column."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

ROW_HEIGHT = 0.28  # inches of plotting area for each category
MINIMUM_HEIGHT = 1.2  # inches
BAR_POINTS = 7.0  # the thickness in points of a bar and of its track
LABEL_ROOM = 0.18  # room right of the track for the column of written values, as a share of the range
TRACK_WASH = 0.6  # how far the track is washed towards the background from grey


@dataclass(frozen=True, slots=True)
class RankingSpec:
    """What a ranking chart draws.

    Attributes:
        rows: The category names, top first.
        amounts: The value of each row.
        colours: The colour of each bar.
        texts: The written value of each row.
        reference: Where the bars start.
        limits: Lower limit, upper limit and ticks of the value axis; the track ends at the last tick.
    """

    rows: list[str]
    amounts: np.ndarray
    colours: list[str]
    texts: list[str]
    reference: float
    limits: tuple[float, ...]


def ranking(
    frame: pd.DataFrame,
    label: str,
    value: str,
    *,
    highlight: Sequence[str] = (),
    sort: bool = True,
    reference: float = 0.0,
    decimals: int = 1,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw a value for each category as a thin bar on a pale track, with the values in a column at the right.

    The track runs the whole length of the axis, so every bar is read against the same full scale as well as against
    its neighbours. The largest value is on top when ``sort`` is set. With ``highlight`` the named categories are in
    the subject colour and the others in the supporting light blue, which directs the eye to the categories the
    figure is about. The written values are aligned in a column, as in :func:`pweza.forest`.

    Args:
        frame: One row for each category.
        label: Column naming the categories.
        value: Column of the values.
        highlight: Categories drawn in the subject colour; all in the subject colour when empty.
        sort: Order the rows by value, the largest on top; first-appearance order when ``False``.
        reference: Where the bars start, 0 for a quantity and 1 for a ratio.
        decimals: Digits after the point of the written values.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` hides it, the capitalised value column by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the number of rows when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If ``highlight`` names a category that is not in the frame.
    """
    check_columns(frame, {"label": label, "value": value})
    rows = frame.sort_values(value, ascending=False, kind="stable") if sort else frame
    names = first_seen(rows[label])
    unknown = set(highlight) - set(names)
    if unknown:
        raise ValueError(f"highlight names {sorted(unknown)}, which are not categories")
    setup = prepare(
        rows,
        {"label": label, "value": value},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel="",
        default_horizontal=value.replace("_", " ").capitalize(),
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        plot_height=None if aspect else max(len(names) * ROW_HEIGHT, MINIMUM_HEIGHT),
        row_names=names,
    )
    palette = setup.style.palette
    amounts = rows[value].to_numpy(dtype=float)
    colours = [palette.subject if not highlight or name in highlight else palette.support for name in names]
    texts = [f"{number:.{decimals}f}".replace("-", "\u2212") for number in amounts]
    spec = RankingSpec(names, amounts, colours, texts, reference, value_limits(amounts, reference))
    return draw_matplotlib(setup, spec) if setup.backend == "matplotlib" else draw_grammar(setup, spec)


def value_limits(amounts: np.ndarray, reference: float) -> tuple[float, ...]:
    """Round limits and ticks that hold the bars and leave room at the right for the column of written values.

    Args:
        amounts: The values.
        reference: Where the bars start.

    Returns:
        The lower limit, the upper limit and the ticks; the last tick is where the track ends.
    """
    low, high = min(float(amounts.min()), reference), max(float(amounts.max()), reference)
    limits = nice_limits([low, high], padding=0.0)
    room = (limits.top - limits.bottom) * LABEL_ROOM
    return (limits.bottom, limits.top + room, *limits.ticks)


def draw_grammar(setup: ChartSetup, spec: RankingSpec) -> Any:
    """Build the ranking chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    count = len(spec.rows)
    shown = pd.DataFrame(
        {
            "value": spec.amounts,
            "start": spec.reference,
            "track_start": spec.limits[0],
            "track_end": spec.limits[-1],
            "row": np.arange(count - 1, -1, -1),
            "colour": spec.colours,
            "at": spec.limits[1],
            "text": spec.texts,
        }
    )
    plot = grammar.ggplot()
    plot = plot + grammar.geom_segment(
        grammar.aes(x="track_start", xend="track_end", y="row", yend="row"),
        data=shown,
        color=style.palette.wash(style.palette.grey, TRACK_WASH),
        size=grammar.line_size(BAR_POINTS),
    )
    plot = plot + grammar.geom_segment(
        grammar.aes(x="start", xend="value", y="row", yend="row", color="colour"),
        data=shown,
        size=grammar.line_size(BAR_POINTS),
    )
    plot = plot + grammar.value_label(
        grammar.aes(x="at", y="row", label="text"),
        shown,
        style.palette.ink,
        style.label_size,
        style.font,
        align="right",
    )
    plot = plot + grammar.scale_color_identity()
    plot = plot + grammar.scale_x_continuous(limits=spec.limits[:2], breaks=list(spec.limits[2:]))
    plot = plot + grammar.scale_y_continuous(
        limits=(-0.6, count - 0.4), breaks=list(range(count - 1, -1, -1)), labels=capitalised(spec.rows)
    )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: RankingSpec) -> Any:
    """Build the ranking chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    count = len(spec.rows)
    positions = np.arange(count - 1, -1, -1)
    track = style.palette.wash(style.palette.grey, TRACK_WASH)
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.hlines(positions, spec.limits[0], spec.limits[-1], colors=track, linewidth=BAR_POINTS, zorder=1)
        axes.hlines(positions, spec.reference, spec.amounts, colors=spec.colours, linewidth=BAR_POINTS, zorder=2)
        for position, text in zip(positions, spec.texts, strict=True):
            axes.text(
                spec.limits[1],
                float(position),
                text,
                ha="right",
                va="center",
                fontsize=style.label_size,
                color=style.palette.ink,
            )
        axes.set_xlim(spec.limits[0], spec.limits[1])
        axes.set_xticks(list(spec.limits[2:]))
        axes.set_ylim(-0.6, count - 0.4)
        axes.set_yticks(positions, capitalised(spec.rows))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
