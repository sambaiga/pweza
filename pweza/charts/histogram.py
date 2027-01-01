"""The histogram: counts in equal bins as pale bars, with an optional dashed level for the expected count."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, check_columns, column_title, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MINIMUM_VALUES = 2  # a histogram needs at least two values
LABEL_BINS = 3  # how many bins the name of the expected level spans
FILL_SHARE = 0.35  # how pale the bars are: a share of white mixed into the subject colour


@dataclass(frozen=True, slots=True)
class HistogramSpec:
    """What a histogram draws.

    Attributes:
        edges: The bin edges, one more than there are bins.
        counts: The number of values in each bin.
        expected: The count each bin would hold under the expectation, or ``None`` without one.
        expected_label: The name written on the dashed level.
    """

    edges: np.ndarray
    counts: np.ndarray
    expected: float | None
    expected_label: str


def expected_count(expected: str | float | None, values: int, bins: int) -> float | None:
    """The count of each bin that an expectation implies.

    Args:
        expected: ``"uniform"`` for equal bins, a number for a count, or ``None``.
        values: How many values the histogram holds.
        bins: How many bins it has.

    Returns:
        The count, or ``None`` when nothing is expected.

    Raises:
        ValueError: If ``expected`` is a string other than ``"uniform"`` or a number below zero.

    Examples:
        >>> expected_count("uniform", 200, 10)
        20.0
    """
    if expected is None:
        return None
    if isinstance(expected, str):
        if expected != "uniform":
            raise ValueError(f"expected must be 'uniform', a count or None, got {expected!r}")
        return values / bins
    if expected < 0:
        raise ValueError("an expected count cannot be below zero")
    return float(expected)


def histogram(
    frame: pd.DataFrame,
    value: str,
    *,
    bins: int = 20,
    span: tuple[float, float] | None = None,
    expected: str | float | None = None,
    expected_label: str = "Expected",
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str = "Count",
    size: str | float = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the counts of one column in equal bins, with an optional dashed level of the expected count.

    The bars are pale with a gap of the background between them, so the eye reads the outline of the distribution and
    not a block of colour. ``expected="uniform"`` draws the count of each bin under a uniform distribution, which is
    the check of a p-value or a probability integral transform; a number draws that count.

    Args:
        frame: The data.
        value: Column of the values to count.
        bins: The number of bins.
        span: The lowest and highest value to count; the range of the data when omitted.
        expected: ``"uniform"``, a count for each bin, or ``None`` for no dashed level.
        expected_label: The name written at the right end of the dashed level.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the column name when omitted.
        ylabel: The vertical axis title.
        size: A size name or a fraction of the text width.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If the column is not in the frame.
        ValueError: If fewer than two values are finite, ``bins`` is below one, or ``expected`` is not valid.
    """
    check_columns(frame, {"value": value})
    values = frame[value].dropna().to_numpy(dtype=float)
    if len(values) < MINIMUM_VALUES:
        raise ValueError(f"a histogram needs at least {MINIMUM_VALUES} values, got {len(values)}")
    if bins < 1:
        raise ValueError(f"bins must be at least 1, got {bins}")
    counts, edges = np.histogram(values, bins=bins, range=span)
    setup = prepare(
        frame,
        {"value": value},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(value),
        default_vertical=ylabel,
        size=size,
        backend=backend,
        style=style,
        kind="line",
    )
    spec = HistogramSpec(edges, counts, expected_count(expected, len(values), bins), expected_label)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, spec)


def label_start(spec: HistogramSpec, bins_wide: int = LABEL_BINS) -> int:
    """The bin at which the name of the expected level starts: where the bars stay lowest over the next few bins.

    Args:
        spec: What to draw.
        bins_wide: How many bins the name spans.

    Returns:
        The index of the first bin.
    """
    last = max(len(spec.counts) - bins_wide, 0)
    return int(np.argmin([spec.counts[start : start + bins_wide].max() for start in range(last + 1)]))


def draw_grammar(setup: ChartSetup, spec: HistogramSpec) -> Any:
    """Build the histogram with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    bars = pd.DataFrame(
        {"left": spec.edges[:-1], "right": spec.edges[1:], "bottom": 0.0, "top": spec.counts.astype(float)}
    )
    plot = grammar.ggplot() + grammar.geom_rect(
        grammar.aes(xmin="left", xmax="right", ymin="bottom", ymax="top"),
        data=bars,
        fill=palette.wash(palette.subject, FILL_SHARE),
        color=palette.background,
        size=grammar.line_size(style.context_width),
    )
    tops = [float(spec.counts.max())]
    if spec.expected is not None:
        tops.append(spec.expected)
        level = pd.DataFrame(
            {"x": [spec.edges[0]], "xend": [spec.edges[-1]], "y": [spec.expected], "yend": [spec.expected]}
        )
        plot = plot + grammar.geom_segment(
            grammar.aes(x="x", xend="xend", y="y", yend="yend"),
            data=level,
            color=palette.ink,
            linetype="dashed",
            size=grammar.line_size(style.context_width * 1.4),
        )
        name = pd.DataFrame({"x": [spec.edges[label_start(spec)]], "y": [spec.expected], "text": [spec.expected_label]})
        plot = plot + grammar.end_label(
            grammar.aes(x="x", y="y", label="text"),
            name.assign(y=spec.expected + 0.06 * max(tops)),
            palette.ink,
            style.label_size,
            style.font,
            palette.background,
            align="left",
        )
    limits = nice_limits(np.array([*tops, 0.0]), from_zero=True)
    ticks = nice_limits(spec.edges, padding=0.0)
    plot = plot + grammar.scale_x_continuous(limits=(spec.edges[0], spec.edges[-1]), breaks=list(ticks.ticks))
    plot = plot + grammar.value_axis(limits)
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, spec: HistogramSpec) -> Any:
    """Build the histogram with matplotlib.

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
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.bar(
            spec.edges[:-1],
            spec.counts,
            width=np.diff(spec.edges),
            align="edge",
            color=palette.wash(palette.subject, FILL_SHARE),
            edgecolor=palette.background,
            linewidth=style.context_width,
        )
        tops = [float(spec.counts.max())]
        if spec.expected is not None:
            tops.append(spec.expected)
            axes.hlines(
                spec.expected,
                spec.edges[0],
                spec.edges[-1],
                color=palette.ink,
                linestyle="--",
                linewidth=style.context_width * 1.4,
            )
            axes.text(
                spec.edges[label_start(spec)],
                spec.expected + 0.06 * max(tops),
                spec.expected_label,
                ha="left",
                va="bottom",
                fontsize=style.label_size,
                color=palette.ink,
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
            )
        limits = nice_limits(np.array([*tops, 0.0]), from_zero=True)
        axes.set_ylim(limits.bottom, limits.top)
        axes.set_yticks(list(limits.ticks))
        axes.set_xlim(spec.edges[0], spec.edges[-1])
        axes.set_xticks(list(nice_limits(spec.edges, padding=0.0).ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
