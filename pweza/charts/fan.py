"""The fan chart: a forecast as a heavy median inside nested bands, with the observed values and the spread width."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import (
    AxisLimits,
    format_ticks,
    horizontal_ticks,
    nice_limits,
    resolve_ticks,
    tick_text,
    with_format,
    with_ticks,
)
from pweza.charts.annotations import (
    Annotations,
    annotations,
    draw_front_matplotlib,
    draw_levels_matplotlib,
    draw_rules_matplotlib,
    draw_spans_matplotlib,
    front_layers,
    level_layers,
    rule_layers,
    span_layers,
)
from pweza.charts.preparation import ChartSetup, check_columns, column_title, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.palette import Palette
from pweza.style import Style

MARKER_SIZE = 3.0  # diameter in points of an observation
MARKER_EDGE = 0.5  # points
DEEPEST_BAND = 0.55  # the tint share of the innermost band; the outermost is the palest
PALEST_BAND = 0.85
CAP_SHARE = 0.012  # half the width of a bracket's end caps, as a share of the horizontal range
LIFT_SHARE = 0.06  # how far a bracket's label sits above its top, as a share of the vertical range


@dataclass(frozen=True, slots=True)
class Bracket:
    """A ruler across the outermost band at one horizontal position.

    Attributes:
        at: The horizontal position of the ruler.
        lower: Where the ruler starts.
        upper: Where the ruler ends.
        text: The label written above it.
    """

    at: float
    lower: float
    upper: float
    text: str


@dataclass(frozen=True, slots=True)
class FanSpec:
    """What a fan chart draws.

    Attributes:
        horizontal: Horizontal axis column.
        median: Column of the central forecast.
        bands: The lower and upper column of each band, outermost first.
        observed: Column of the observed values, or ``None``.
        brackets: The rulers across the outer band.
        marks: The shaded spans, dotted reference lines, vertical rules and written notes.
        limits: Limits and ticks of the vertical axis.
        ticks: Horizontal ticks, or empty for the engine's own.
        fills: The fill of each band, outermost first.
        tick_labels: The text of the horizontal ticks when a format was asked for, else empty.
    """

    horizontal: str
    median: str
    bands: tuple[tuple[str, str], ...]
    observed: str | None
    brackets: tuple[Bracket, ...]
    marks: Annotations
    limits: AxisLimits
    ticks: tuple[float, ...]
    fills: tuple[str, ...]
    tick_labels: tuple[str, ...] = ()


def band_fills(palette: Palette, colour: str, count: int) -> tuple[str, ...]:
    """Tints of a colour that deepen from the outermost band to the innermost.

    Args:
        palette: The palette whose background the bands fade into.
        colour: The subject colour.
        count: The number of bands.

    Returns:
        One fill for each band, outermost first.

    Examples:
        >>> from pweza.palette import OCEAN
        >>> len(band_fills(OCEAN, "#0369A1", 3))
        3
    """
    shares = np.linspace(PALEST_BAND, DEEPEST_BAND, count) if count > 1 else np.array([0.8])
    return tuple(palette.wash(colour, float(share)) for share in shares)


def make_brackets(
    frame: pd.DataFrame, horizontal: str, outer: tuple[str, str], positions: Sequence[float], unit: str
) -> tuple[Bracket, ...]:
    """The ruler of the outer band at each requested position, labelled with its width.

    Args:
        frame: The data.
        horizontal: Horizontal axis column.
        outer: The lower and upper column of the outermost band.
        positions: Horizontal positions; each uses the row nearest to it.
        unit: The unit written after the width, such as ``"kW"``.

    Returns:
        One bracket for each position.

    Raises:
        ValueError: If a position lies outside the data.
    """
    low, high = float(frame[horizontal].min()), float(frame[horizontal].max())
    outside = [position for position in positions if not low <= position <= high]
    if outside:
        raise ValueError(f"widths_at {outside} lie outside the data, which runs from {low} to {high}")
    brackets = []
    for position in positions:
        row = frame.iloc[int((frame[horizontal] - position).abs().to_numpy().argmin())]
        lower, upper = float(row[outer[0]]), float(row[outer[1]])
        text = f"Width {upper - lower:.1f} {unit}".rstrip()
        brackets.append(Bracket(float(row[horizontal]), lower, upper, text))
    return tuple(brackets)


def fan(
    frame: pd.DataFrame,
    horizontal: str,
    median: str,
    *,
    bands: Sequence[tuple[str, str]],
    observed: str | None = None,
    widths_at: Sequence[float] = (),
    unit: str = "",
    reference: float | Sequence[float] | None = None,
    xticks: Sequence[float] | str | None = None,
    yticks: Sequence[float] | None = None,
    xformat: str | None = None,
    yformat: str | None = None,
    limits: AxisLimits | None = None,
    spans: Sequence[tuple[float, float]] | None = None,
    notes: Sequence[tuple[float, float, str]] | None = None,
    rules: Sequence[tuple[float, str]] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw a forecast as a heavy median line inside nested bands that deepen towards the median.

    The subject colour carries the whole figure: the bands are tints of it, the median is the heavy line, and the
    observed values are small hollow markers in the highlight colour. Name the bands in the caption, since a fan has
    no legend. ``widths_at`` adds a ruler across the outermost band at chosen positions, labelled with its width, to
    show that the spread changes along the axis.

    Args:
        frame: One row for each position along the horizontal axis, sorted.
        horizontal: Horizontal axis column, such as the hour of the day.
        median: Column of the central forecast.
        bands: The lower and upper column of each band, outermost first, such as the 10 to 90 and the 25 to 75 interval.
        observed: Column of the observed values, drawn as hollow markers; none when omitted.
        widths_at: Horizontal positions at which to draw a ruler across the outermost band.
        unit: The unit written after a ruler's width, such as ``"kW"``.
        reference: Height or heights of dotted reference lines, such as zero.
        xticks: Horizontal tick positions, for example ``range(0, 25, 6)``, or ``"hours"`` for one day.
        yticks: Vertical tick positions; the axis widens to hold them. Round ticks from the data when omitted.
        xformat: Text of the horizontal ticks: ``"percent"``, ``"thousands"``, ``"compact"`` or a format string.
        yformat: Text of the vertical ticks, in the same formats; ``"percent"`` reads values as shares (0.25 is 25 %).
        limits: Limits and ticks of the vertical axis from :func:`pweza.shared_limits`; computed from the data when
            omitted.
        spans: Horizontal ranges to shade behind the bands, each ``(start, end)``, for a window such as a peak.
        notes: Text written on the plot in ink with a halo, each ``(x, y, text)`` at data positions.
        rules: Dotted vertical lines, each ``(x, label)``, with the label centred on the line below the top of the
            plot; use them to mark a chosen value or the date of a change. The label may be empty.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised median column by default, ``""`` to hide it.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the style's line aspect when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If no band is given.
        ValueError: If a position in ``widths_at`` lies outside the data.
    """
    if not bands:
        raise UnsupportedFeatureError("a fan needs at least one band: pass bands=[(lower, upper), ...]")
    named = {"horizontal": horizontal, "median": median, "observed": observed}
    named.update(
        {
            f"band {index} {edge}": column
            for index, pair in enumerate(bands)
            for edge, column in zip(("lower", "upper"), pair, strict=True)
        }
    )
    check_columns(frame, named)
    setup = prepare(
        frame,
        named,
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(horizontal),
        default_vertical=column_title(median),
        size=size,
        backend=backend,
        style=style,
        kind="line",
        aspect=aspect,
    )
    marks = annotations(spans, reference, notes, rules)
    levels = list(marks.levels) + [note.y for note in marks.notes]
    brackets = make_brackets(frame, horizontal, tuple(bands[0]), widths_at, unit)
    heights = [frame[median]] + [frame[column] for pair in bands for column in pair]
    heights += [frame[observed]] if observed else []
    fixed = limits
    limits = fixed or nice_limits(*heights, levels, [bracket.upper for bracket in brackets])
    if brackets and fixed is None:
        lift = (limits.top - limits.bottom) * 2.5 * LIFT_SHARE
        limits = nice_limits(*heights, levels, [bracket.upper + lift for bracket in brackets])
    limits = with_format(with_ticks(limits, yticks), yformat)
    x_ticks = resolved if (resolved := resolve_ticks(xticks)) is not None else horizontal_ticks(frame[horizontal])
    tick_labels = format_ticks(x_ticks, xformat) if xformat else ()
    spec = FanSpec(
        horizontal,
        median,
        tuple(tuple(pair) for pair in bands),
        observed,
        brackets,
        marks,
        limits,
        x_ticks,
        band_fills(setup.style.palette, setup.style.palette.subject, len(bands)),
        tick_labels,
    )
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def bracket_segments(spec: FanSpec, span: float) -> pd.DataFrame:
    """The stem and the two end caps of every bracket as segments.

    Args:
        spec: What to draw.
        span: The horizontal range of the data.

    Returns:
        One row per segment with ``x``, ``xend``, ``y`` and ``yend``.
    """
    cap = span * CAP_SHARE
    rows = []
    for bracket in spec.brackets:
        rows.append((bracket.at, bracket.at, bracket.lower, bracket.upper))
        rows.extend((bracket.at - cap, bracket.at + cap, edge, edge) for edge in (bracket.lower, bracket.upper))
    return pd.DataFrame(rows, columns=["x", "xend", "y", "yend"])


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: FanSpec) -> Any:
    """Build the fan chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    plot = grammar.ggplot()
    for layer in span_layers(grammar, style, spec.marks, spec.limits.bottom, spec.limits.top):
        plot = plot + layer
    for (lower, upper), fill in zip(spec.bands, spec.fills, strict=True):
        edges = grammar.aes(x=spec.horizontal, ymin=lower, ymax=upper)
        plot = plot + grammar.geom_ribbon(edges, data=frame, fill=fill, alpha=1.0, size=0)
    for layer in level_layers(grammar, style, spec.marks) + rule_layers(grammar, style, spec.marks):
        plot = plot + layer
    plot = plot + grammar.geom_line(
        grammar.aes(x=spec.horizontal, y=spec.median),
        data=frame,
        color=palette.subject,
        size=grammar.line_size(style.subject_width),
    )
    if spec.observed:
        plot = plot + grammar.geom_point(
            grammar.aes(x=spec.horizontal, y=spec.observed),
            data=frame,
            color=palette.highlight,
            shape=grammar.hollow_circle,
            fill=palette.background,
            size=grammar.marker_size(MARKER_SIZE),
            stroke=MARKER_EDGE,
        )
    if spec.brackets:
        span = float(frame[spec.horizontal].max() - frame[spec.horizontal].min())
        segments = bracket_segments(spec, span)
        plot = plot + grammar.geom_segment(
            grammar.aes(x="x", xend="xend", y="y", yend="yend"),
            data=segments,
            color=palette.ink,
            size=grammar.line_size(style.context_width * 2),
        )
        lift = (spec.limits.top - spec.limits.bottom) * LIFT_SHARE
        notes = pd.DataFrame([{"x": item.at, "y": item.upper + lift, "text": item.text} for item in spec.brackets])
        plot = plot + grammar.end_label(
            grammar.aes(x="x", y="y", label="text"),
            notes,
            palette.ink,
            style.note_size,
            style.font,
            palette.background,
            align="centre",
        )
    for layer in front_layers(grammar, style, spec.marks, spec.limits):
        plot = plot + layer
    plot = plot + grammar.value_axis(spec.limits)
    if spec.ticks:
        plot = plot + grammar.scale_x_continuous(
            breaks=list(spec.ticks), labels=list(spec.tick_labels) or tick_text(spec.ticks)
        )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: FanSpec) -> Any:
    """Build the fan chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    x = frame[spec.horizontal]
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        draw_spans_matplotlib(axes, style, spec.marks)
        for (lower, upper), fill in zip(spec.bands, spec.fills, strict=True):
            axes.fill_between(x, frame[lower], frame[upper], color=fill, linewidth=0, zorder=1)
        draw_levels_matplotlib(axes, style, spec.marks)
        draw_rules_matplotlib(axes, style, spec.marks)
        draw_front_matplotlib(axes, style, spec.marks, spec.limits)
        axes.plot(x, frame[spec.median], color=palette.subject, linewidth=style.subject_width, zorder=3)
        if spec.observed:
            axes.plot(
                x,
                frame[spec.observed],
                linestyle="none",
                marker="o",
                markersize=MARKER_SIZE,
                markerfacecolor=palette.background,
                markeredgecolor=palette.highlight,
                markeredgewidth=MARKER_EDGE,
                zorder=4,
            )
        cap = float(x.max() - x.min()) * CAP_SHARE
        lift = (spec.limits.top - spec.limits.bottom) * LIFT_SHARE
        for bracket in spec.brackets:
            stem = ([bracket.at, bracket.at], [bracket.lower, bracket.upper])
            caps = [([bracket.at - cap, bracket.at + cap], [edge, edge]) for edge in (bracket.lower, bracket.upper)]
            for xs, ys in (stem, *caps):
                axes.plot(xs, ys, color=palette.ink, linewidth=style.context_width * 2, zorder=5)
            axes.text(
                bracket.at,
                bracket.upper + lift,
                bracket.text,
                ha="center",
                va="bottom",
                fontsize=style.note_size,
                color=palette.ink,
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
                zorder=6,
            )
        axes.set_ylim(spec.limits.bottom, spec.limits.top)
        pyplot.set_value_ticks(axes, spec.limits)
        if spec.ticks:
            axes.set_xticks(list(spec.ticks), list(spec.tick_labels) or None)
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
