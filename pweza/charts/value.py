"""The value curves: the relative value of a forecast against the cost-loss ratio, with the best ratio marked."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import AxisLimits, nice_limits
from pweza.charts.preparation import ChartSetup, check_columns, first_seen, group_colours, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MARKER_POINTS = 3.6  # the diameter in points of the marker on the best ratio
LABEL_LIFT = 0.05  # how far a curve's name sits above its last point, as a share of the vertical range
HEADROOM = 0.1  # the room above the highest value for a name written over it, as a share of the value range


@dataclass(frozen=True, slots=True)
class ValueSpec:
    """What a value chart draws.

    Attributes:
        ratio: Column of the cost-loss ratios.
        value: Column of the relative values.
        by: Column naming the curves, or ``None`` for one curve.
        log: Whether the ratio axis is logarithmic.
        mark_best: Whether the best ratio of each curve is marked.
        names: The curve names in order of first appearance.
        colours: The colour of each curve.
        vertical: Limits of the vertical axis.
    """

    ratio: str
    value: str
    by: str | None
    log: bool
    mark_best: bool
    names: list[str]
    colours: list[str]
    vertical: AxisLimits


def value_curves(
    frame: pd.DataFrame,
    ratio: str,
    value: str,
    *,
    by: str | None = None,
    log: bool = True,
    mark_best: bool = True,
    colours: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str = "Cost-loss ratio",
    ylabel: str = "Relative value",
    size: str | float = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the relative value of a forecast against the cost-loss ratio of the user, one curve for each forecast.

    A user with a cost-loss ratio near one gains little from a forecast and one far from it gains more, so the value
    of a forecast is a curve and not a number. The dotted line at zero is the value of the climatology, or of always
    acting or never acting; a curve below it is worse than no forecast. The best ratio of each curve is marked by one
    point in the highlight colour, and each curve is named above that point, where the curves are furthest apart.

    Args:
        frame: One row for each ratio and curve.
        ratio: Column of the cost-loss ratios, above zero.
        value: Column of the relative values; one is the value of a perfect forecast.
        by: Column naming the curves; one curve when omitted.
        log: Whether the ratio axis is logarithmic, as is usual when ratios span decades.
        mark_best: Whether to mark the ratio at which each curve is highest.
        colours: Hex colours in order of first appearance; the palette categories when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title.
        ylabel: The vertical axis title.
        size: A size name or a fraction of the text width.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a ratio is not above zero on a logarithmic axis, or the frame has no finite value.
    """
    check_columns(frame, {"ratio": ratio, "value": value, "by": by})
    kept = frame.dropna(subset=[ratio, value])
    if kept.empty:
        raise ValueError("a value chart needs at least one row with both values present")
    if log and (kept[ratio] <= 0).any():
        raise ValueError(f"{ratio!r} must be above zero on a logarithmic axis")
    setup = prepare(
        kept,
        {"ratio": ratio, "value": value, "by": by},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=xlabel,
        default_vertical=ylabel,
        size=size,
        backend=backend,
        style=style,
        kind="line",
    )
    names = first_seen(kept[by]) if by else [""]
    chosen = list(colours) if colours else group_colours(setup.style.palette, len(names), mark_best)
    values = kept[value].to_numpy(dtype=float)
    vertical = nice_limits(values, np.array([0.0, values.max() + HEADROOM * (values.max() - min(values.min(), 0.0))]))
    spec = ValueSpec(ratio, value, by, log, mark_best, names, chosen, vertical)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, kept, spec)


def curves(frame: pd.DataFrame, spec: ValueSpec) -> list[pd.DataFrame]:
    """The points of each curve, sorted by ratio.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One frame for each curve in the order of ``spec.names``.
    """
    if spec.by is None:
        return [frame.sort_values(spec.ratio)]
    keyed = frame.assign(key=frame[spec.by].astype(str))
    return [keyed[keyed["key"] == name].sort_values(spec.ratio) for name in spec.names]


def best_points(frame: pd.DataFrame, spec: ValueSpec) -> pd.DataFrame:
    """The row at which each curve is highest.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One row for each curve, in the order of ``spec.names``.
    """
    return pd.concat([points.loc[[points[spec.value].idxmax()]] for points in curves(frame, spec)])


def peak_names(frame: pd.DataFrame, spec: ValueSpec) -> pd.DataFrame:
    """Where each curve's name is written: just above its best point, ending at it.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One row for each named curve, with the ratio, the lifted value, the text and the colour index.
    """
    lift = LABEL_LIFT * (spec.vertical.top - spec.vertical.bottom)
    best = best_points(frame, spec)
    return pd.DataFrame(
        {
            spec.ratio: best[spec.ratio].to_numpy(),
            spec.value: best[spec.value].to_numpy() + lift,
            "text": [name[:1].upper() + name[1:] for name in spec.names],
            "index": range(len(spec.names)),
        }
    ).loc[[bool(name) for name in spec.names]]


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: ValueSpec) -> Any:
    """Build the value chart with lets-plot or plotnine.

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
    low, high = float(frame[spec.ratio].min()), float(frame[spec.ratio].max())
    zero = pd.DataFrame({"x": [low], "xend": [high], "y": [0.0], "yend": [0.0]})
    plot = grammar.ggplot() + grammar.geom_segment(
        grammar.aes(x="x", xend="xend", y="y", yend="yend"),
        data=zero,
        color=palette.grey_dark,
        linetype="dotted",
        size=grammar.line_size(style.context_width * 1.2),
    )
    for points, colour in zip(curves(frame, spec), spec.colours, strict=True):
        plot = plot + grammar.geom_line(
            grammar.aes(x=spec.ratio, y=spec.value),
            data=points,
            color=colour,
            size=grammar.line_size(style.subject_width),
        )
    names = peak_names(frame, spec)
    for index, colour in enumerate(spec.colours):
        row = names[names["index"] == index]
        if len(row):
            plot = plot + grammar.end_label(
                grammar.aes(x=spec.ratio, y=spec.value, label="text"),
                row,
                palette.readable(colour),
                style.label_size,
                style.font,
                palette.background,
                align="right",
            )
    if spec.mark_best:
        plot = plot + grammar.geom_point(
            grammar.aes(x=spec.ratio, y=spec.value),
            data=best_points(frame, spec),
            color=palette.highlight,
            fill=palette.highlight,
            shape=grammar.hollow_circle,
            size=grammar.marker_size(MARKER_POINTS),
        )
    plot = plot + (grammar.scale_x_log10() if spec.log else grammar.scale_x_continuous())
    plot = plot + grammar.value_axis(spec.vertical)
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: ValueSpec) -> Any:
    """Build the value chart with matplotlib.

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
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        axes.axhline(0.0, color=palette.grey_dark, linestyle=":", linewidth=style.context_width * 1.2)
        for points, colour in zip(curves(frame, spec), spec.colours, strict=True):
            axes.plot(points[spec.ratio], points[spec.value], color=colour, linewidth=style.subject_width)
        for _, row in peak_names(frame, spec).iterrows():
            axes.text(
                row[spec.ratio],
                row[spec.value],
                row["text"],
                ha="right",
                va="bottom",
                fontsize=style.label_size,
                color=palette.readable(spec.colours[int(row["index"])]),
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
            )
        if spec.mark_best:
            best = best_points(frame, spec)
            axes.scatter(
                best[spec.ratio],
                best[spec.value],
                s=MARKER_POINTS**2,
                color=palette.highlight,
                zorder=4,
            )
        if spec.log:
            axes.set_xscale("log")
        axes.set_ylim(spec.vertical.bottom, spec.vertical.top)
        axes.set_yticks(list(spec.vertical.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
