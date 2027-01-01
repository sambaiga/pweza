"""The forest chart: an estimate and its interval for each row, coloured by which side of the reference it falls."""

from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, prepare
from pweza.engines.grammar import Grammar
from pweza.style import Style

ROW_HEIGHT = 0.28  # inches of plotting area for each row, with one more for the header
MINIMUM_HEIGHT = 1.2  # inches, so that two rows are not squashed
NOISE_POINTS = 6.0  # the thickness in points of the grey bar that shows the noise of the estimate
MARKER_POINTS = 3.4  # the diameter in points of the estimate's marker
HEADER_ROW = " "  # the empty row above the estimates that holds the names of the two sides
LABEL_ROOM = 0.16  # room right of the widest interval for the column of printed estimates, as a share of the range
LABEL_PAD = 0.012  # the gap between the reference line and the names of its two sides, as a share of the range


@dataclass(frozen=True, slots=True)
class ForestSpec:
    """What a forest chart draws.

    Attributes:
        rows: The row names, first row on top.
        colours: The colour of each row, in the same order.
        reference: Where the reference line is drawn, or ``None`` for plain estimates with no reference.
        noise: Half of the grey bar behind each row, or ``None`` for no bar.
        texts: The printed estimate of each row.
        sides: The names of the side left of the reference and of the side right of it; ``None`` without a reference.
    """

    rows: list[str]
    colours: list[str]
    reference: float | None
    noise: np.ndarray | None
    texts: list[str]
    sides: tuple[str, str] | None


def forest(
    frame: pd.DataFrame,
    label: str,
    estimate: str,
    low: str,
    high: str,
    *,
    noise: str | None = None,
    lower_is_better: bool = True,
    reference: float | None = 0.0,
    change: bool = True,
    sort: bool = True,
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
    """Draw an estimate and its interval for each row, with a dotted reference line.

    The estimates are printed in a column at the right, and the two sides of the reference are named above the rows.
    An interval entirely on the better side of the ``reference`` is drawn in the subject colour, one entirely on the
    worse side in the highlight colour and one that crosses it in grey, so the eye reads which differences are clear
    of the reference. An optional grey bar behind a row shows how far the estimate moves by chance alone, for example
    twice the spread between random seeds; an interval inside the bar is not an effect.

    Args:
        frame: One row for each estimate.
        label: Column naming each row.
        estimate: Column of the estimates, such as a difference from a reference method in per cent.
        low: Column of the lower ends of the intervals.
        high: Column of the upper ends of the intervals.
        noise: Column of the half-width of the grey bar behind each row; none drawn when omitted. A missing value
            leaves that row without a bar.
        lower_is_better: Whether an estimate below the reference is the better side; ``False`` for a score such as
            coverage-width error that should be large.
        reference: The value of the reference line, zero for a difference; ``None`` draws no line, which needs
            ``change=False``.
        change: Whether the estimates are changes from the reference. ``False`` draws plain quantities, such as a
            quoted life or a rate: every interval is in the subject colour, the two sides are not named and the
            estimates are printed without a sign; the reference, when given, is a dotted level such as a warranty.
        sort: Order the rows best first, the better side of the reference at the top; first-appearance order when
            ``False``.
        decimals: Digits after the point of the printed estimates.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; ``""`` hides it, the capitalised estimate column by default.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the number of rows when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a row has an interval with ``low`` above ``high``, ``reference`` is ``None`` for changes,
        or ``noise`` is given without a reference.
    """
    columns = {"label": label, "estimate": estimate, "low": low, "high": high, "noise": noise}
    check_columns(frame, columns)
    if (frame[low] > frame[high]).any():
        raise ValueError(f"an interval has {low!r} above {high!r}")
    if reference is None and (change or noise is not None):
        raise ValueError("changes and noise bars are measured from a reference, so give one")
    rows = frame.sort_values(estimate, ascending=lower_is_better, kind="stable") if sort else frame
    rows = rows.reset_index(drop=True).assign(key=lambda table: table[label].astype(str))
    setup = prepare(
        rows,
        columns,
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel="",
        default_horizontal=estimate.replace("_", " ").capitalize(),
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        plot_height=None if aspect else max((len(rows) + 1) * ROW_HEIGHT, MINIMUM_HEIGHT),
        row_names=rows["key"],
    )
    palette = setup.style.palette
    if not change:
        colours = [palette.subject] * len(rows)
        texts = [f"{value:.{decimals}f}" for value in rows[estimate]]
        sides = None
    else:
        better = (rows[high] < reference) if lower_is_better else (rows[low] > reference)
        worse = (rows[low] > reference) if lower_is_better else (rows[high] < reference)
        colours = np.where(better, palette.subject, np.where(worse, palette.highlight, palette.grey_dark)).tolist()
        texts = [signed(value, decimals) for value in rows[estimate]]
        sides = ("Better", "Worse") if lower_is_better else ("Worse", "Better")
    bars = None if noise is None else rows[noise].to_numpy(dtype=float)
    spec = ForestSpec(list(rows["key"]), colours, reference, bars, texts, sides)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, rows, spec, estimate, low, high)


def signed(value: float, decimals: int = 1) -> str:
    """A value with its sign, written with a true minus.

    Args:
        value: The number.
        decimals: Digits after the point.

    Returns:
        The text, such as ``"+2.4"`` or ``"\u221212.5"``.

    Examples:
        >>> signed(2.44), signed(-12.5), signed(0.0)
        ('+2.4', '\u221212.5', '0.0')
    """
    text = f"{value:+.{decimals}f}"
    if float(text) == 0:
        text = f"{0:.{decimals}f}"
    return text.replace("-", "\u2212")


def horizontal_limits(rows: pd.DataFrame, spec: ForestSpec, low: str, high: str) -> tuple[float, ...]:
    """The round limits and ticks that hold every interval, noise bar, the printed estimates and the reference line.

    Args:
        rows: The data.
        spec: What to draw.
        low: Column of the lower ends.
        high: Column of the upper ends.

    Returns:
        The lower limit, the upper limit and the ticks.
    """
    edges = [float(rows[low].min()), float(rows[high].max())]
    if spec.reference is not None:
        edges.append(spec.reference)
    if spec.reference is not None and spec.noise is not None and np.isfinite(spec.noise).any():
        reach = 2 * float(np.nanmax(spec.noise))
        edges += [spec.reference - reach, spec.reference + reach]
    limits = nice_limits(edges, padding=0.0)
    room = (limits.top - limits.bottom) * LABEL_ROOM
    return (limits.bottom, limits.top + room, *limits.ticks)


def tick_labels(limits: tuple[float, ...]) -> list[str]:
    """The text of the ticks, written with a true minus so that every engine agrees.

    Args:
        limits: The limits from :func:`horizontal_limits`.

    Returns:
        One text for each tick.

    Examples:
        >>> tick_labels((-15.0, 5.0, -10.0, 0.0, 5.0))
        ['\u221210', '0', '5']
    """
    return [f"{tick:g}".replace("-", "\u2212") for tick in limits[2:]]


def draw_grammar(setup: ChartSetup, rows: pd.DataFrame, spec: ForestSpec, estimate: str, low: str, high: str) -> Any:
    """Build the forest chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        rows: The data in display order.
        spec: What to draw.
        estimate: Column of the estimates.
        low: Column of the lower ends.
        high: Column of the upper ends.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    limits = horizontal_limits(rows, spec, low, high)
    pad = (limits[1] - limits[0]) * LABEL_PAD
    shown = rows.assign(colour=spec.colours, at=limits[1], text=spec.texts)
    plot = grammar.ggplot()
    if spec.noise is not None:
        bars = shown.assign(left=spec.reference - 2 * spec.noise, right=spec.reference + 2 * spec.noise).dropna(
            subset=["left"]
        )
        plot = plot + grammar.geom_segment(
            grammar.aes(x="left", xend="right", y="key", yend="key"),
            data=bars,
            color=palette.wash(palette.grey, 0.5),
            size=grammar.line_size(NOISE_POINTS),
        )
    if spec.reference is not None:
        ends = pd.DataFrame({"x": [spec.reference], "first": [spec.rows[-1]], "last": [HEADER_ROW]})
        plot = plot + grammar.geom_segment(
            grammar.aes(x="x", xend="x", y="first", yend="last"),
            data=ends,
            color=palette.ink,
            linetype="dotted",
            size=grammar.line_size(style.context_width * 1.2),
        )
    plot = plot + grammar.geom_segment(
        grammar.aes(x=low, xend=high, y="key", yend="key", color="colour"),
        data=shown,
        size=grammar.line_size(style.second_width),
    )
    plot = plot + grammar.geom_point(
        grammar.aes(x=estimate, y="key", color="colour"), data=shown, size=grammar.marker_size(MARKER_POINTS)
    )
    plot = plot + grammar.value_label(
        grammar.aes(x="at", y="key", label="text"), shown, palette.ink, style.label_size, style.font, align="right"
    )
    if spec.sides is not None and spec.reference is not None:
        sides = pd.DataFrame(
            {
                "x": [spec.reference - pad, spec.reference + pad],
                "key": HEADER_ROW,
                "text": list(spec.sides),
            }
        )
        for part, align in ((sides.iloc[[0]], "right"), (sides.iloc[[1]], "left")):
            plot = plot + grammar.value_label(
                grammar.aes(x="x", y="key", label="text"),
                part,
                palette.grey_dark,
                style.label_size,
                style.font,
                align=align,
            )
    plot = plot + grammar.scale_color_identity()
    plot = plot + grammar.scale_x_continuous(
        limits=(limits[0], limits[1]), breaks=list(limits[2:]), labels=tick_labels(limits)
    )
    plot = plot + grammar.scale_y_discrete(
        limits=[*spec.rows[::-1], HEADER_ROW], labels=[*capitalised(spec.rows[::-1]), ""]
    )
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(setup: ChartSetup, rows: pd.DataFrame, spec: ForestSpec, estimate: str, low: str, high: str) -> Any:
    """Build the forest chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        rows: The data in display order.
        spec: What to draw.
        estimate: Column of the estimates.
        low: Column of the lower ends.
        high: Column of the upper ends.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    count = len(spec.rows)
    positions = np.arange(count - 1, -1, -1)
    limits = horizontal_limits(rows, spec, low, high)
    pad = (limits[1] - limits[0]) * LABEL_PAD
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        if spec.noise is not None:
            for position, reach in zip(positions, spec.noise, strict=True):
                if np.isfinite(reach):
                    axes.plot(
                        [spec.reference - 2 * reach, spec.reference + 2 * reach],
                        [position, position],
                        color=palette.wash(palette.grey, 0.5),
                        linewidth=NOISE_POINTS,
                        solid_capstyle="butt",
                        zorder=1,
                    )
        if spec.reference is not None:
            axes.vlines(
                spec.reference,
                0 - 0.5,
                count,
                color=palette.ink,
                linestyle=":",
                linewidth=style.context_width * 1.2,
                zorder=2,
            )
        axes.hlines(positions, rows[low], rows[high], colors=spec.colours, linewidth=style.second_width, zorder=3)
        axes.scatter(rows[estimate], positions, s=MARKER_POINTS**2, c=spec.colours, zorder=4)
        for position, text in zip(positions, spec.texts, strict=True):
            axes.text(
                limits[1], float(position), text, ha="right", va="center", fontsize=style.label_size, color=palette.ink
            )
        if spec.sides is not None and spec.reference is not None:
            names: list[tuple[float, str, Literal["left", "right"]]] = [
                (-pad, spec.sides[0], "right"),
                (pad, spec.sides[1], "left"),
            ]
            for offset, text, align in names:
                axes.text(
                    spec.reference + offset,
                    count,
                    text,
                    ha=align,
                    va="center",
                    fontsize=style.label_size,
                    color=palette.grey_dark,
                )
        axes.set_xlim(limits[0], limits[1])
        axes.set_ylim(-0.6, count + 0.5)
        axes.set_xticks(list(limits[2:]), tick_labels(limits))
        axes.set_yticks(positions, capitalised(spec.rows))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
