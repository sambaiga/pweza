"""The change chart: one bar for each model or method, drawn from zero, for its change against a reference."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.axes import AxisLimits, nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MINUS = "\u2212"
ROW_HEIGHT = 0.3  # inches of plotting area for each row
MINIMUM_HEIGHT = 1.2
LABEL_PADDING = 0.3  # share of the range of the changes left beyond each end for the printed value
BAR_POINTS = 7.0  # thickness of a bar, in points
SUBJECT_BAR_POINTS = 9.0


@dataclass(frozen=True, slots=True)
class ChangeSpec:
    """What a change chart draws.

    Attributes:
        label: Column naming each row.
        change: Column of the change against the reference, as a fraction (``-0.25`` is a quarter lower).
        rows: The row names, best first.
        colours: The bar colour of each row, in order.
        weights: The bar thickness in points of each row, in order.
        text: The printed value of each row, in order.
        limits: The axis limits and ticks.
    """

    label: str
    change: str
    rows: list[str]
    colours: list[str]
    weights: list[float]
    text: list[str]
    limits: AxisLimits


def percent(value: float) -> str:
    """A fraction as a percentage with a true minus sign, and a plus sign for a positive change.

    Args:
        value: The fraction; ``0.123`` is 12.3 %.

    Returns:
        The text, with no decimals from 10 % up and one below.

    Examples:
        >>> percent(-0.123), percent(0.04), percent(0.0)
        ('\u221212%', '+4.0%', '0%')
    """
    points = value * 100
    if abs(points) < 0.05:
        return "0%"
    digits = 0 if abs(points) >= 10 else 1
    text = f"{abs(points):.{digits}f}%"
    return f"{MINUS if points < 0 else '+'}{text}"


def tick_text(value: float) -> str:
    """A tick of the change axis: a percentage with a true minus sign and no plus sign.

    Args:
        value: The fraction.

    Returns:
        The text.

    Examples:
        >>> tick_text(-0.25), tick_text(0.5), tick_text(0.0)
        ('\u221225%', '50%', '0%')
    """
    return percent(value).lstrip("+")


def change_bars(
    frame: pd.DataFrame,
    label: str,
    change: str,
    *,
    subject: str | None = None,
    lower_is_better: bool = True,
    reference: str = "the reference",
    title: str | None = None,
    xlabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw each row's change against a reference as a horizontal bar from zero, best first, with its value printed.

    Zero is the reference. A bar on the worse side of zero is drawn in the highlight colour, so a model that is no
    better than the reference is seen at once; the subject is drawn in the subject colour and a little thicker, and
    every other bar in grey. The value is printed at the bar end, so the axis needs no reading.

    Args:
        frame: One row for each model or method.
        label: Column naming each row.
        change: Column of the change against the reference, as a fraction: ``-0.25`` is a quarter lower.
        subject: The row to emphasise, such as the proposed method; none when omitted.
        lower_is_better: Whether a lower value of the measure is better, as for an error; when ``False`` a positive
            change is the good one.
        reference: The name of the reference, used in the axis title.
        title: The figure title.
        xlabel: The horizontal axis title; "Change against <reference>" when omitted, ``""`` to hide it.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the rows when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If ``subject`` is not a row.
    """
    check_columns(frame, {"label": label, "change": change})
    ordered = frame.assign(key=frame[label].astype(str)).sort_values(change, ascending=lower_is_better, kind="stable")
    if subject is not None and subject not in set(ordered["key"]):
        raise ValueError(f"the subject {subject!r} is not a row of {label!r}")
    setup = prepare(
        frame,
        {"label": label, "change": change},
        title=title,
        xlabel=xlabel,
        ylabel="",
        default_horizontal=f"Change against {reference}",
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        plot_height=None if aspect else max(len(ordered) * ROW_HEIGHT, MINIMUM_HEIGHT),
    )
    palette = setup.style.palette
    worse = ordered[change] > 0 if lower_is_better else ordered[change] < 0
    colours = [
        palette.subject if row == subject else palette.highlight if is_worse else palette.grey_dark
        for row, is_worse in zip(ordered["key"], worse, strict=True)
    ]
    weights = [SUBJECT_BAR_POINTS if row == subject else BAR_POINTS for row in ordered["key"]]
    low, high = min(float(ordered[change].min()), 0.0), max(float(ordered[change].max()), 0.0)
    room = max(high - low, 1e-9) * LABEL_PADDING  # beyond each end, for the printed value
    limits = nice_limits([low - room, high + room, 0.0], padding=0.0)
    spec = ChangeSpec(
        label, change, list(ordered["key"]), colours, weights, [percent(value) for value in ordered[change]], limits
    )
    drawn = ordered.reset_index(drop=True)
    return draw_matplotlib(setup, drawn, spec) if setup.backend == "matplotlib" else draw_grammar(setup, drawn, spec)


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: ChangeSpec) -> Any:
    """Build the change chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data, best first.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    palette = setup.style.palette
    shown = frame.assign(
        zero=0.0,
        colour=spec.colours,
        weight=[grammar.line_size(points) for points in spec.weights],
        text=spec.text,
        side=[value < 0 for value in frame[spec.change]],
        end=frame[spec.change] + [(-1 if value < 0 else 1) * 0.015 * spec.limits.top for value in frame[spec.change]],
    )
    bars = grammar.aes(x="zero", xend=spec.change, y="key", yend="key", color="colour", size="weight")
    plot = grammar.ggplot() + grammar.geom_vline(xintercept=0.0, color=palette.ink, size=grammar.line_size(0.6))
    plot = plot + grammar.geom_segment(bars, data=shown)
    font, points = setup.style.font, setup.style.label_size
    for side, align in ((True, "right"), (False, "left")):
        part = shown[shown["side"] == side]
        if len(part):
            mapping = grammar.aes(x="end", y="key", label="text")
            plot = plot + grammar.value_label(mapping, part, palette.ink, points, font, align=align)
    plot = plot + grammar.scale_color_identity() + grammar.scale_size_identity()
    plot = plot + grammar.scale_x_continuous(
        limits=(spec.limits.bottom, spec.limits.top),
        breaks=list(spec.limits.ticks),
        labels=[tick_text(tick) for tick in spec.limits.ticks],
    )
    plot = plot + grammar.scale_y_discrete(limits=spec.rows[::-1], labels=capitalised(spec.rows[::-1]))
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: ChangeSpec) -> Any:
    """Build the change chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data, best first.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    palette = setup.style.palette
    positions = list(range(len(spec.rows) - 1, -1, -1))
    values = frame[spec.change].to_numpy()
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        row_points = setup.height / max(len(spec.rows), 1) * 72 * 0.4
        heights = [min(weight, row_points * 1.3) / row_points * 0.5 for weight in spec.weights]
        axes.barh(positions, values, height=heights, color=spec.colours, zorder=2)
        axes.axvline(0.0, color=palette.ink, linewidth=setup.style.context_width * 1.2, zorder=3)
        pad = 0.015 * spec.limits.top
        for position, value, text in zip(positions, values, spec.text, strict=True):
            axes.text(
                value + (-pad if value < 0 else pad),
                position,
                text,
                ha="right" if value < 0 else "left",
                va="center",
                fontsize=setup.style.label_size,
                color=palette.ink,
            )
        axes.set_xlim(spec.limits.bottom, spec.limits.top)
        axes.set_xticks(list(spec.limits.ticks), [tick_text(tick) for tick in spec.limits.ticks])
        axes.set_yticks(positions, capitalised(spec.rows))
        axes.set_ylim(-0.6, len(spec.rows) - 0.4)
        pyplot.apply_titles(axes, setup.titles, setup.style)
    return figure
