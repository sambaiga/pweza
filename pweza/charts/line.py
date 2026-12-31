"""The line chart: one or several series over an ordered axis, with an optional interval band."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, column_title, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.errors import UnsupportedFeatureError
from pweza.style import Style


@dataclass(frozen=True, slots=True)
class LineSpec:
    """What a line chart draws.

    Attributes:
        horizontal: Horizontal axis column.
        vertical: Vertical axis column.
        by: Column naming the lines, or ``None`` for one line.
        lower: Lower edge column of the band, or ``None``.
        upper: Upper edge column of the band, or ``None``.
        names: The values of ``by`` in order of first appearance; empty without ``by``.
        colours: One colour per name, or one colour without ``by``.
    """

    horizontal: str
    vertical: str
    by: str | None
    lower: str | None
    upper: str | None
    names: list[str]
    colours: list[str]


def line(
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    *,
    by: str | None = None,
    lower: str | None = None,
    upper: str | None = None,
    colours: Sequence[str] | None = None,
    title: str | None = None,
    xlabel: str | None = None,
    ylabel: str | None = None,
    size: str = "column",
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw ``vertical`` against ``horizontal`` as a line, one line per value of ``by``, with an optional band.

    Use it for a series over time or over a horizon. Give ``lower`` and ``upper`` to shade an interval, for
    example a forecast interval; the band is drawn in the palette's band colour behind the lines.

    Args:
        frame: The data, one row per point, in plotting order.
        horizontal: Column of the horizontal axis, numeric or datetime.
        vertical: Column of the vertical axis.
        by: Column whose values name the lines; at most four.
        lower: Column of the lower edge of the band; needs ``upper``.
        upper: Column of the upper edge of the band; needs ``lower``.
        colours: Hex colours for the lines in order of first appearance; the palette series when omitted.
        title: The figure title.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        ylabel: The vertical axis title; the capitalised column name by default, ``""`` to hide it.
        size: ``"column"``, ``"half"``, ``"slide"`` or ``"phone"``.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure: a lets-plot plot, a plotnine ``ggplot`` or a matplotlib ``Figure``.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        UnsupportedFeatureError: If only one of ``lower`` and ``upper`` is given.
        UnknownChoiceError: If the size, style or engine is not valid.
    """
    if (lower is None) != (upper is None):
        raise UnsupportedFeatureError("a band needs both lower and upper")
    setup = prepare(
        frame,
        {"horizontal": horizontal, "vertical": vertical, "by": by, "lower": lower, "upper": upper},
        title=title,
        xlabel=xlabel,
        ylabel=ylabel,
        default_horizontal=column_title(horizontal),
        default_vertical=column_title(vertical),
        size=size,
        backend=backend,
        style=style,
    )
    names = first_seen(frame[by]) if by else []
    chosen = list(colours) if colours else list(setup.style.palette.categories(max(len(names), 1)))
    spec = LineSpec(horizontal, vertical, by, lower, upper, names, chosen)
    return draw_matplotlib(setup, frame, spec) if setup.backend == "matplotlib" else draw_grammar(setup, frame, spec)


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> Any:
    """Build the line chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    plot = grammar.ggplot()
    if spec.lower:
        edges = {"x": spec.horizontal, "ymin": spec.lower, "ymax": spec.upper}
        if spec.by:
            edges["group"] = spec.by
        band = grammar.geom_ribbon(
            grammar.aes(**edges),
            data=frame.dropna(subset=[spec.lower, spec.upper]),
            fill=setup.style.palette.band,
            alpha=0.8,
            size=0,
        )
        plot = plot + band
    width = setup.style.line_width
    if spec.by:
        lines = grammar.geom_line(
            grammar.aes(x=spec.horizontal, y=spec.vertical, color=spec.by), data=frame, size=width
        )
        plot = (
            plot
            + lines
            + grammar.scale_color_manual(values=spec.colours, limits=spec.names, labels=capitalised(spec.names))
        )
    else:
        plot = plot + grammar.geom_line(
            grammar.aes(x=spec.horizontal, y=spec.vertical), data=frame, color=spec.colours[0], size=width
        )
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height, legend=bool(spec.by))


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: LineSpec) -> Any:
    """Build the line chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    with pyplot.styled_figure(setup.style, setup.width, setup.height) as (figure, axes):
        groups = (
            [(name, frame[frame[spec.by].astype(str) == name]) for name in spec.names] if spec.by else [("", frame)]
        )
        for (name, part), colour in zip(groups, spec.colours, strict=False):
            if spec.lower and spec.upper:
                axes.fill_between(
                    part[spec.horizontal],
                    part[spec.lower],
                    part[spec.upper],
                    color=setup.style.palette.band,
                    alpha=0.8,
                    linewidth=0,
                )
            axes.plot(
                part[spec.horizontal], part[spec.vertical], color=colour, label=capitalised([name])[0] if name else None
            )
        pyplot.apply_titles(axes, setup.titles, setup.style)
        if spec.by:
            pyplot.legend_below(axes, len(spec.names))
    return figure
