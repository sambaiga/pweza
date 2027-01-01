"""The fold chart: the windows of every fold of a backtest as one horizontal bar each, on a time axis."""

from dataclasses import dataclass
from typing import Any

import pandas as pd

from pweza.charts.preparation import ChartSetup, capitalised, check_columns, first_seen, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

ROW_HEIGHT = 0.16  # inches of plotting area for each fold
MINIMUM_HEIGHT = 1.2  # inches, so that two folds are not squashed
BAR_SHARE = 0.7  # the thickness of a bar as a share of its row
SHORT_SPAN_DAYS = 270  # up to this span a tick every quarter, up to twice it every half year, beyond it every year
DAY = pd.Timedelta(days=1)


@dataclass(frozen=True, slots=True)
class FoldSpec:
    """What a fold chart draws.

    Attributes:
        fold: Column naming the fold.
        part: Column naming the window, such as train or test.
        folds: The fold names, first row on top.
        parts: The window names in order of first appearance.
        colours: The colour of each window name.
        ticks: The positions of the time axis ticks in days since 1970-01-01.
        tick_labels: The text of each tick.
    """

    fold: str
    part: str
    folds: list[str]
    parts: list[str]
    colours: list[str]
    ticks: list[float]
    tick_labels: list[str]


def folds(
    frame: pd.DataFrame,
    fold: str,
    part: str,
    start: str,
    end: str,
    *,
    colours: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str = "",
    ylabel: str = "Fold",
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw every fold's windows as one horizontal bar each, so the design of a backtest can be read at a glance.

    A fold is a row and each window of it (train, validation, calibration, test) is a coloured bar from its start
    to its end. The first window is grey, the last is the subject colour and those between take the supporting
    colours, so the eye finds the test windows and sees whether they move forward without overlapping training data.

    Args:
        frame: One row for each window of each fold.
        fold: Column naming the fold, top to bottom in order of first appearance.
        part: Column naming the window; the order of first appearance sets the order of the legend.
        start: Column of the first timestamp of the window.
        end: Column of the last timestamp of the window.
        colours: One hex colour for each window name in order of first appearance; derived from the palette when
            omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; hidden by default because the tick labels are dates.
        ylabel: The vertical axis title.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the number of folds when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a window ends before it starts, or the number of colours differs from the number of windows.
    """
    check_columns(frame, {"fold": fold, "part": part, "start": start, "end": end})
    begin, finish = pd.to_datetime(frame[start]), pd.to_datetime(frame[end])
    if (finish < begin).any():
        raise ValueError(f"a window has {end!r} before {start!r}")
    names = first_seen(frame[fold])
    setup = prepare(
        frame,
        {"fold": fold, "part": part, "start": start, "end": end},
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
        aspect=aspect,
        plot_height=None if aspect else max(len(names) * ROW_HEIGHT, MINIMUM_HEIGHT),
        row_names=names,
        legend=True,
    )
    parts = first_seen(frame[part])
    chosen = list(colours) if colours else window_colours(setup, len(parts))
    if len(chosen) != len(parts):
        raise ValueError(f"{len(parts)} windows need {len(parts)} colours, got {len(chosen)}")
    ticks, labels = time_ticks(begin.min(), finish.max())
    spec = FoldSpec(fold, part, names, parts, chosen, ticks, labels)
    shown = frame.assign(
        key=frame[fold].astype(str),
        label=frame[part].astype(str),
        first=(begin - pd.Timestamp(0)) / DAY,
        last=(finish - pd.Timestamp(0)) / DAY,
    )
    return (draw_matplotlib if setup.backend == "matplotlib" else draw_grammar)(setup, shown, spec)


def window_colours(setup: ChartSetup, count: int) -> list[str]:
    """The colours of the windows: grey first, the subject colour last and the supporting colours between.

    Args:
        setup: The style.
        count: The number of windows.

    Returns:
        One colour for each window.

    Examples:
        >>> from pweza.charts.preparation import prepare
        >>> setup = prepare(
        ...     pd.DataFrame({"a": [1]}),
        ...     {},
        ...     title=None,
        ...     xlabel="",
        ...     ylabel="",
        ...     default_horizontal="",
        ...     default_vertical="",
        ...     size="column",
        ...     backend="matplotlib",
        ...     style=None,
        ... )
        >>> len(window_colours(setup, 3))
        3
    """
    palette = setup.style.palette
    middle = [palette.support, palette.highlight, palette.band]
    if count <= 1:
        return [palette.subject][:count]
    return [palette.grey, *middle[: count - 2], palette.subject]


def time_ticks(first: pd.Timestamp | str, last: pd.Timestamp | str) -> tuple[list[float], list[str]]:
    """Ticks for a time axis: every quarter for a short span, every half year for a longer one, then every year.

    Args:
        first: The start of the axis.
        last: The end of the axis.

    Returns:
        The tick positions in days since 1970-01-01 and their text, such as ``"Jan 2024"``.

    Examples:
        >>> time_ticks(pd.Timestamp("2024-01-01"), pd.Timestamp("2024-08-31"))[1]
        ['Jan 2024', 'Apr 2024', 'Jul 2024']
    """
    begin, end = pd.Timestamp(first), pd.Timestamp(last)
    span = (end.value - begin.value) / DAY.value
    months = (1, 4, 7, 10) if span <= SHORT_SPAN_DAYS else (1, 7) if span <= 2 * SHORT_SPAN_DAYS else (1,)
    dates = pd.date_range(begin, end, freq="MS")
    kept = [date for date in dates if date.month in months]
    pattern = "%Y" if months == (1,) else "%b %Y"  # a tick every year is just the year
    return [float((date - pd.Timestamp(0)) / DAY) for date in kept], [date.strftime(pattern) for date in kept]


def draw_grammar(setup: ChartSetup, frame: pd.DataFrame, spec: FoldSpec) -> Any:
    """Build the fold chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        frame: The data with ``key``, ``label``, ``first`` and ``last`` columns.
        spec: What to draw.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    rank = {name: index for index, name in enumerate(spec.folds[::-1])}
    shown = frame.assign(low=frame["key"].map(rank) - BAR_SHARE / 2, high=frame["key"].map(rank) + BAR_SHARE / 2)
    plot = grammar.ggplot() + grammar.geom_rect(
        grammar.aes(xmin="first", xmax="last", ymin="low", ymax="high", fill="label"), data=shown, size=0
    )
    plot = plot + grammar.scale_fill_manual(values=spec.colours, limits=spec.parts, labels=capitalised(spec.parts))
    if grammar.pixels:  # lets-plot draws a dark border round a filled legend key unless its size is zero
        plot = plot + grammar.guides(fill=grammar.guide_legend(override_aes={"size": 0}))
    plot = plot + grammar.scale_x_continuous(breaks=spec.ticks, labels=spec.tick_labels)
    plot = plot + grammar.scale_y_continuous(
        breaks=list(rank.values()), labels=list(rank), limits=(-0.5, len(rank) - 0.5)
    )
    return grammar.finish(plot, setup.style, setup.titles, setup.width, setup.height)


def draw_matplotlib(setup: ChartSetup, frame: pd.DataFrame, spec: FoldSpec) -> Any:
    """Build the fold chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        frame: The data with ``key``, ``label``, ``first`` and ``last`` columns.
        spec: What to draw.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    positions = {name: len(spec.folds) - 1 - index for index, name in enumerate(spec.folds)}
    with pyplot.styled_figure(setup.style, setup.width, setup.height, setup.panel) as (figure, axes):
        for name, colour in zip(spec.parts, spec.colours, strict=True):
            rows = frame[frame["label"] == name]
            axes.barh(
                rows["key"].map(positions),
                rows["last"] - rows["first"],
                left=rows["first"],
                height=BAR_SHARE,
                color=colour,
                linewidth=0,
                label=capitalised([name])[0],
            )
        axes.set_yticks(list(positions.values()), list(positions))
        axes.set_xticks(spec.ticks, spec.tick_labels)
        axes.set_ylim(-0.5, len(spec.folds) - 0.5)
        pyplot.apply_titles(axes, setup.titles, setup.style)
        pyplot.legend_below(axes, len(spec.parts))
    return figure
