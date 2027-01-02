"""The waterfall chart: a level, the steps that change it one after another, and the level they reach, by row."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.forest import signed
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

BAR_WIDTH = 0.7  # as a share of the space of a step
ROW_HEIGHT = 0.3  # inches of plotting area for each step
MINIMUM_HEIGHT = 1.2  # inches
LABEL_ROOM = 0.14  # room beyond the longest bar for its written value, as a share of the range
LABEL_GAP = 0.015  # the distance of a written value beyond its bar, as a share of the range


@dataclass(frozen=True, slots=True)
class WaterfallSpec:
    """What a waterfall chart draws.

    Attributes:
        names: The step names in order.
        bottoms: The lower end of each bar.
        tops: The upper end of each bar.
        levels: The level after each step, where the connector to the next bar starts.
        colours: The colour of each bar.
        texts: The written value of each bar.
        limits: Lower limit, upper limit and ticks of the value axis.
    """

    names: list[str]
    bottoms: np.ndarray
    tops: np.ndarray
    levels: np.ndarray
    colours: list[str]
    texts: list[str]
    limits: tuple[float, ...]


def waterfall(
    frame: pd.DataFrame,
    label: str,
    value: str,
    *,
    totals: Sequence[str] = (),
    lower_is_better: bool = True,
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
    """Draw the steps that take one level to another as floating bars, one row for each step, joined by connectors.

    Each row is a step in order. A row named in ``totals`` is an absolute level drawn from zero, such as the start and
    the end; every other row is a change added to the level reached so far and drawn from that level. A change that
    improves the quantity is in the subject colour and one that worsens it in the highlight colour, and the totals
    are grey. It shows where a difference between two levels comes from, for example the change in error that each
    feature adds.

    Args:
        frame: One row for each step, in order.
        label: Column naming the steps.
        value: Column of the levels for the totals and the changes for the other steps.
        totals: The steps that are absolute levels.
        lower_is_better: Whether a fall is the better direction, as for an error; ``False`` for a score to maximise.
        decimals: Digits after the point of the written values.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` hides it, the capitalised value column by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the style's aspect for this chart when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If ``totals`` names a step that is not in the frame.
    """
    check_columns(frame, {"label": label, "value": value})
    names = first_seen(frame[label])
    unknown = set(totals) - set(names)
    if unknown:
        raise ValueError(f"totals names {sorted(unknown)}, which are not steps")
    setup = prepare(
        frame,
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
    spec = build_spec(setup, frame[value].to_numpy(dtype=float), names, set(totals), lower_is_better, decimals)
    return draw_matplotlib(setup, spec) if setup.backend == "matplotlib" else draw_grammar(setup, spec)


def build_spec(
    setup: ChartSetup, values: np.ndarray, names: list[str], totals: set[str], lower_is_better: bool, decimals: int
) -> WaterfallSpec:
    """Turn the steps into the ends, colours and texts of the bars.

    Args:
        setup: Style, engine, size and titles.
        values: The value of each step.
        names: The step names.
        totals: The steps that are absolute levels.
        lower_is_better: Whether a fall is the better direction.
        decimals: Digits after the point of the written values.

    Returns:
        What to draw.
    """
    palette = setup.style.palette
    is_total = np.array([name in totals for name in names])
    steps = np.where(is_total, 0.0, values)
    levels = np.empty(len(values))
    running = 0.0
    for index, (total, number) in enumerate(zip(is_total, values, strict=True)):
        running = number if total else running + number
        levels[index] = running
    starts = np.where(is_total, 0.0, levels - steps)
    bottoms, tops = np.minimum(starts, levels), np.maximum(starts, levels)
    better = np.asarray(values < 0) == lower_is_better
    colours = [
        palette.grey_dark if total else palette.subject if good else palette.highlight
        for total, good in zip(is_total.tolist(), better.tolist(), strict=True)
    ]
    texts = [
        f"{number:.{decimals}f}".replace("-", "\u2212") if total else signed(number, decimals)
        for total, number in zip(is_total, values, strict=True)
    ]
    low, high = min(float(bottoms.min()), 0.0), float(tops.max())
    limits = nice_limits([low, high + (high - low) * LABEL_ROOM], padding=0.0)
    return WaterfallSpec(names, bottoms, tops, levels, colours, texts, (limits.bottom, limits.top, *limits.ticks))


def positions(count: int) -> np.ndarray:
    """The vertical position of each step, the first on top.

    Args:
        count: The number of steps.

    Returns:
        The positions, from ``count - 1`` down to 0.
    """
    return np.arange(count - 1, -1, -1)


def connectors(spec: WaterfallSpec) -> pd.DataFrame:
    """The dotted segments that carry the level from one bar to the next.

    Args:
        spec: What to draw.

    Returns:
        One row for each gap, with ``upper`` and ``lower`` positions and the ``level`` they join at.
    """
    at = positions(len(spec.names))
    return pd.DataFrame({"upper": at[:-1] - BAR_WIDTH / 2, "lower": at[1:] + BAR_WIDTH / 2, "level": spec.levels[:-1]})


def draw_grammar(setup: ChartSetup, spec: WaterfallSpec) -> Any:
    """Build the waterfall chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    count = len(spec.names)
    half = BAR_WIDTH / 2
    at = positions(count)
    bars = pd.DataFrame(
        {"bottom": at - half, "top": at + half, "left": spec.bottoms, "right": spec.tops, "colour": spec.colours}
    )
    labels = pd.DataFrame({"x": spec.tops + (spec.limits[1] - spec.limits[0]) * LABEL_GAP, "y": at, "text": spec.texts})
    plot = grammar.ggplot()
    plot = plot + grammar.geom_rect(
        grammar.aes(xmin="left", xmax="right", ymin="bottom", ymax="top", fill="colour"), data=bars, size=0
    )
    if count > 1:
        plot = plot + grammar.geom_segment(
            grammar.aes(x="level", xend="level", y="upper", yend="lower"),
            data=connectors(spec),
            color=style.palette.grey_dark,
            linetype="dotted",
            size=grammar.line_size(style.context_width * 1.2),
        )
    plot = plot + grammar.value_label(
        grammar.aes(x="x", y="y", label="text"), labels, style.palette.ink, style.label_size, style.font, align="left"
    )
    plot = plot + grammar.scale_fill_identity()
    plot = plot + grammar.scale_x_continuous(limits=spec.limits[:2], breaks=list(spec.limits[2:]))
    plot = plot + grammar.scale_y_continuous(
        limits=(-0.6, count - 0.4), breaks=list(at), labels=capitalised(spec.names)
    )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: WaterfallSpec) -> Any:
    """Build the waterfall chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    count = len(spec.names)
    at = positions(count)
    gap = (spec.limits[1] - spec.limits[0]) * LABEL_GAP
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.barh(at, spec.tops - spec.bottoms, left=spec.bottoms, height=BAR_WIDTH, color=spec.colours, linewidth=0)
        for _, row in connectors(spec).iterrows():
            axes.plot(
                [row["level"]] * 2,
                [row["upper"], row["lower"]],
                color=style.palette.grey_dark,
                linestyle=":",
                linewidth=style.context_width * 1.2,
            )
        for position, top, text in zip(at, spec.tops, spec.texts, strict=True):
            axes.text(
                top + gap, position, text, ha="left", va="center", fontsize=style.label_size, color=style.palette.ink
            )
        axes.set_ylim(-0.6, count - 0.4)
        axes.set_yticks(at, capitalised(spec.names))
        axes.set_xlim(spec.limits[0], spec.limits[1])
        axes.set_xticks(list(spec.limits[2:]))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
