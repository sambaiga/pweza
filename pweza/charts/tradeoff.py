"""The coverage and width chart: how wide each method's intervals are against how often they hold."""

from dataclasses import dataclass, replace
from typing import Any

import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

MARKER_POINTS = 3.4  # the diameter in points of the marker of an interval level
LINE_ALPHA = 0.6  # how strongly the line that joins a method's levels is drawn


@dataclass(frozen=True, slots=True)
class TradeoffSpec:
    """What a coverage and width chart draws.

    Attributes:
        width: Column of the interval widths.
        coverage: Column of the observed coverages.
        level: Column of the nominal levels.
        by: Column naming the methods.
        names: The method names in order of first appearance.
        colours: The colour of each method.
        levels: The distinct nominal levels, ascending.
    """

    width: str
    coverage: str
    level: str
    by: str
    names: list[str]
    colours: list[str]
    levels: list[float]


def coverage_width(
    frame: pd.DataFrame,
    width: str,
    coverage: str,
    level: str,
    by: str,
    *,
    colours: list[str] | None = None,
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
    """Draw each method's coverage against its interval width at every nominal level, with the nominal levels dotted.

    A method that holds its level sits on the dotted line of that level, and among those the narrower one is better.
    A method above the line buys coverage with width, and one below it is too narrow. Coverage and width are
    diagnostics: neither decides a comparison alone. Each dotted line is named by its level at the right edge.

    Args:
        frame: One row for each method and nominal level.
        width: Column of the interval widths, such as the mean width divided by the range of the target.
        coverage: Column of the observed coverage, between 0 and 1.
        level: Column of the nominal level, between 0 and 1, such as 0.9.
        by: Column naming the methods.
        colours: Hex colours in order of first appearance; the palette categories when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised ``width`` column by default.
        ylabel: The vertical axis title; the capitalised ``coverage`` column by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the style's ``cloud`` aspect when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a coverage or level lies outside 0 to 1.
    """
    check_columns(frame, {"width": width, "coverage": coverage, "level": level, "by": by})
    for name in (coverage, level):
        if ((frame[name] < 0) | (frame[name] > 1)).any():
            raise ValueError(f"{name!r} must lie between 0 and 1")
    setup = prepare(
        frame,
        {"width": width, "coverage": coverage, "level": level, "by": by},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=width.replace("_", " ").capitalize(),
        default_vertical=coverage.replace("_", " ").capitalize(),
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        legend=True,
    )
    names = first_seen(frame[by])
    chosen = list(colours) if colours else list(setup.style.palette.categories(len(names)))
    spec = TradeoffSpec(width, coverage, level, by, names, chosen, sorted(frame[level].unique().tolist()))
    shown = frame.assign(key=frame[by].astype(str)).sort_values(level, kind="stable")
    return (draw_matplotlib if setup.backend == "matplotlib" else draw_grammar)(setup, shown, spec)


def limits(frame: pd.DataFrame, spec: TradeoffSpec) -> tuple[Any, Any]:
    """Round limits of the two axes, with room at the right for the labels of the nominal levels.

    Args:
        frame: The data.
        spec: What to draw.

    Returns:
        The horizontal and the vertical axis limits.
    """
    horizontal = nice_limits([0.0, float(frame[spec.width].max())], padding=0.0)
    wide = nice_limits([*frame[spec.coverage].tolist(), *spec.levels], padding=0.08)
    vertical = replace(
        wide, top=min(wide.top, 1.0), ticks=tuple(tick for tick in wide.ticks if tick <= 1.0)
    )  # no coverage above 1
    return horizontal, vertical


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: TradeoffSpec) -> Any:
    """Build the coverage and width chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data sorted by level, with a ``key`` column naming the method.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    horizontal, vertical = limits(frame, spec)
    nominal = pd.DataFrame(
        {
            "y": spec.levels,
            "left": horizontal.bottom,
            "right": horizontal.top,
            "text": [f"{v:.0%}" for v in spec.levels],
        }
    )
    plot = grammar.ggplot() + grammar.geom_segment(
        grammar.aes(x="left", xend="right", y="y", yend="y"),
        data=nominal,
        color=palette.grey_dark,
        linetype="dotted",
        size=grammar.line_size(style.context_width * 1.2),
    )
    plot = plot + grammar.end_label(
        grammar.aes(x="right", y="y", label="text"),
        nominal,
        palette.grey_dark,
        style.note_size,
        style.font,
        palette.background,
        align="right",
    )
    plot = plot + grammar.geom_line(
        grammar.aes(x=spec.width, y=spec.coverage, color="key"),
        data=frame,
        alpha=LINE_ALPHA,
        size=grammar.line_size(style.second_width),
    )
    plot = plot + grammar.geom_point(
        grammar.aes(x=spec.width, y=spec.coverage, color="key"), data=frame, size=grammar.point_size(MARKER_POINTS)
    )
    plot = plot + grammar.scale_color_manual(values=spec.colours, limits=spec.names, labels=capitalised(spec.names))
    plot = plot + grammar.scale_x_continuous(limits=(horizontal.bottom, horizontal.top), breaks=list(horizontal.ticks))
    plot = plot + grammar.scale_y_continuous(limits=(vertical.bottom, vertical.top), breaks=list(vertical.ticks))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: TradeoffSpec) -> Any:
    """Build the coverage and width chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data sorted by level, with a ``key`` column naming the method.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    horizontal, vertical = limits(frame, spec)
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        for nominal in spec.levels:
            axes.axhline(nominal, color=palette.grey_dark, linestyle=":", linewidth=style.context_width * 1.2, zorder=1)
            axes.text(
                horizontal.top,
                nominal,
                f"{nominal:.0%}",
                ha="right",
                va="bottom",
                fontsize=style.note_size,
                color=palette.grey_dark,
                path_effects=[withStroke(linewidth=2.5, foreground=palette.background)],
            )
        for name, colour in zip(spec.names, spec.colours, strict=True):
            rows = frame[frame["key"] == name]
            axes.plot(
                rows[spec.width], rows[spec.coverage], color=colour, alpha=LINE_ALPHA, linewidth=style.second_width
            )
            axes.scatter(
                rows[spec.width],
                rows[spec.coverage],
                color=colour,
                s=MARKER_POINTS**2,
                zorder=3,
                label=capitalised([name])[0],
            )
        axes.set_xlim(horizontal.bottom, horizontal.top)
        axes.set_ylim(vertical.bottom, vertical.top)
        axes.set_xticks(list(horizontal.ticks))
        axes.set_yticks(list(vertical.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
        pyplot.legend_below(axes, len(spec.names))
    return figure
