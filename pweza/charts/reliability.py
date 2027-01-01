"""The reliability chart: the observed frequency against the forecast probability, with the diagonal of calibration."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

LABEL_LIFT = 0.045  # how far a curve's name sits above its last point, in the units of the axis
MARKER_POINTS = 3.0  # the diameter in points of the marker at each bin


@dataclass(frozen=True, slots=True)
class ReliabilitySpec:
    """What a reliability chart draws.

    Attributes:
        forecast: Column of the forecast probabilities or nominal levels.
        observed: Column of the observed frequencies.
        by: Column naming the curves, or ``None`` for one curve.
        names: The curve names in order of first appearance.
        colours: The colour of each curve.
    """

    forecast: str
    observed: str
    by: str | None
    names: list[str]
    colours: list[str]


def reliability(
    frame: pd.DataFrame,
    forecast: str,
    observed: str,
    *,
    by: str | None = None,
    colours: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str = "Forecast probability",
    ylabel: str = "Observed frequency",
    size: str | float = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the observed frequency against the forecast probability, with the diagonal of perfect calibration.

    The plot is square and both axes run from 0 to 1. A curve on the dotted diagonal is calibrated; one above it
    forecasts too low a probability, one below it too high. Each curve is named at its right end, so the chart has no
    legend. The frame is one row for each bin, such as the output of a binning of forecast probabilities, or one row
    for each nominal quantile level with its observed frequency.

    Args:
        frame: One row for each point of a curve.
        forecast: Column of the forecast probabilities or nominal levels, between 0 and 1.
        observed: Column of the observed frequencies, between 0 and 1.
        by: Column naming the curves; one curve when omitted.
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
        ValueError: If a forecast or observed value lies outside 0 to 1.
    """
    check_columns(frame, {"forecast": forecast, "observed": observed, "by": by})
    for name in (forecast, observed):
        if ((frame[name] < 0) | (frame[name] > 1)).any():
            raise ValueError(f"{name!r} must lie between 0 and 1")
    setup = prepare(
        frame,
        {"forecast": forecast, "observed": observed, "by": by},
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
        kind="cloud",
        aspect=1.0,
    )
    names = first_seen(frame[by]) if by else [""]
    chosen = list(colours) if colours else list(setup.style.palette.categories(len(names)))
    spec = ReliabilitySpec(forecast, observed, by, names, chosen)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, frame, spec)


def curves(frame: pd.DataFrame, spec: ReliabilitySpec) -> list[pd.DataFrame]:
    """The points of each curve, sorted by forecast probability.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        One frame for each curve in the order of ``spec.names``.
    """
    if spec.by is None:
        return [frame.sort_values(spec.forecast)]
    keyed = frame.assign(key=frame[spec.by].astype(str))
    return [keyed[keyed["key"] == name].sort_values(spec.forecast) for name in spec.names]


def label_lifts(frame: pd.DataFrame, spec: ReliabilitySpec) -> dict[str, float]:
    """How far each curve's name sits from its last point: the highest curve's name above it, the others below.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        A signed distance in the units of the vertical axis for each curve name.
    """
    ends = {
        name: float(points[spec.observed].iloc[-1])
        for name, points in zip(spec.names, curves(frame, spec), strict=True)
    }
    top = max(ends, key=ends.__getitem__)
    return {name: LABEL_LIFT if name == top else -LABEL_LIFT for name in spec.names}


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: ReliabilitySpec) -> Any:
    """Build the reliability chart with lets-plot or plotnine.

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
    diagonal = pd.DataFrame({"x": [0.0], "y": [0.0], "xend": [1.0], "yend": [1.0]})
    plot = grammar.ggplot() + grammar.geom_segment(
        grammar.aes(x="x", xend="xend", y="y", yend="yend"),
        data=diagonal,
        color=palette.grey_dark,
        linetype="dotted",
        size=grammar.line_size(style.context_width * 1.2),
    )
    lifts = label_lifts(frame, spec)
    for points, colour, name in zip(curves(frame, spec), spec.colours, spec.names, strict=True):
        plot = plot + grammar.geom_line(
            grammar.aes(x=spec.forecast, y=spec.observed),
            data=points,
            color=colour,
            size=grammar.line_size(style.subject_width),
        )
        plot = plot + grammar.geom_point(
            grammar.aes(x=spec.forecast, y=spec.observed),
            data=points,
            color=colour,
            fill=palette.background,
            shape=grammar.hollow_circle,
            size=grammar.marker_size(MARKER_POINTS),
        )
        if name:
            last = points.iloc[[-1]].assign(text=name[:1].upper() + name[1:])
            last = last.assign(**{spec.observed: last[spec.observed] + lifts[name]})
            plot = plot + grammar.end_label(
                grammar.aes(x=spec.forecast, y=spec.observed, label="text"),
                last,
                palette.readable(colour),
                style.label_size,
                style.font,
                palette.background,
                align="right",
            )
    unit = nice_limits([0.0, 1.0], padding=0.0)
    plot = plot + grammar.scale_x_continuous(limits=(0, 1), breaks=list(unit.ticks))
    plot = plot + grammar.scale_y_continuous(limits=(0, 1), breaks=list(unit.ticks))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: ReliabilitySpec) -> Any:
    """Build the reliability chart with matplotlib.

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
        axes.plot([0, 1], [0, 1], color=palette.grey_dark, linestyle=":", linewidth=style.context_width * 1.2)
        lifts = label_lifts(frame, spec)
        for points, colour, name in zip(curves(frame, spec), spec.colours, spec.names, strict=True):
            axes.plot(
                points[spec.forecast],
                points[spec.observed],
                color=colour,
                linewidth=style.subject_width,
                marker="o",
                markersize=MARKER_POINTS,
                markerfacecolor=palette.background,
                markeredgecolor=colour,
            )
            if name:
                last = points.iloc[-1]
                axes.text(
                    last[spec.forecast],
                    last[spec.observed] + lifts[name],
                    name[:1].upper() + name[1:],
                    ha="right",
                    va="center",
                    fontsize=style.label_size,
                    color=palette.readable(colour),
                    path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
                )
        axes.set_xlim(0, 1)
        axes.set_ylim(0, 1)
        unit = nice_limits([0.0, 1.0], padding=0.0)
        axes.set_xticks(list(unit.ticks))
        axes.set_yticks(list(unit.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
