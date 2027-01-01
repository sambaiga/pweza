"""The ridgeline chart: one density curve for each group, stacked and ordered by median, with a band and its share."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.annotations import annotations, draw_spans_matplotlib, span_layers
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, column_title, prepare
from pweza.densities import density_grid, gaussian_density
from pweza.engines.grammar import Grammar
from pweza.style import Style

MINIMUM_VALUES = 2  # a density needs at least two values
ROW_HEIGHT = 0.42  # inches of plotting area for each ridge
MINIMUM_HEIGHT = 1.4  # inches, so that two ridges are not squashed
OVERLAP = 1.6  # the height of the tallest ridge, in rows: above 1 the ridges overlap
FILL_SHARE = 0.55  # how pale the fill under a ridge is
SHARE_ROOM = 0.16  # the width of the column of shares, as a share of the horizontal range
TAIL = 0.012  # a ridge's outline is left out where it is lower than this many rows, so tails do not draw a baseline
HEADER_LIFT = 0.35  # the height of the column header above the top ridge's baseline, in rows


@dataclass(frozen=True, slots=True)
class Ridge:
    """One group's ridge.

    Attributes:
        name: The group's name.
        baseline: The vertical position of the ridge's foot.
        density: The density at each grid position, scaled so that the tallest ridge is ``OVERLAP`` rows high.
        median: The group's median.
        height: The scaled density at the median.
        share: The share of the group's values inside the band, or ``None`` without a band.
        colour: The ridge's colour.
    """

    name: str
    baseline: float
    density: np.ndarray
    median: float
    height: float
    share: float | None
    colour: str


def ridgeline(
    frame: pd.DataFrame,
    value: str,
    by: str,
    *,
    band: tuple[float, float] | None = None,
    band_title: str = "In band",
    bandwidth: float | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the distribution of ``value`` for each group as a stacked ridge, ordered by median.

    The group with the highest median is at the top. Each ridge has a dashed line at its median. A ``band`` is a
    pale window behind every ridge, for the region that matters, such as the errors a decision can tolerate, and a
    column at the right prints the share of each group's values inside it. The groups are named on the vertical axis.

    Args:
        frame: One row for each observation.
        value: Column of the values.
        by: Column naming the groups.
        band: The lower and upper end of the region that matters; none drawn when omitted.
        band_title: The header of the column of shares.
        bandwidth: The kernel's standard deviation; Silverman's rule for each group when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the height follows the number of groups when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a group has fewer than two finite values, or the band does not start before it ends.
    """
    check_columns(frame, {"value": value, "by": by})
    names = list(dict.fromkeys(frame[by].astype(str)))
    setup = prepare(
        frame,
        {"value": value, "by": by},
        title=title,
        subtitle=subtitle,
        source=source,
        xlabel=xlabel,
        ylabel="",
        default_horizontal=column_title(value),
        default_vertical="",
        size=size,
        backend=backend,
        style=style,
        kind="cloud",
        aspect=aspect,
        plot_height=None if aspect else max(len(names) * ROW_HEIGHT, MINIMUM_HEIGHT),
        row_names=names,
    )
    shown = annotations(None if band is None else [band], None, None)
    samples = {name: frame.loc[frame[by].astype(str) == name, value].dropna().to_numpy(dtype=float) for name in names}
    for name, values in samples.items():
        if values.size < MINIMUM_VALUES:
            raise ValueError(f"the group {name!r} has {values.size} finite values; a density needs at least 2")
    grid = density_grid(np.concatenate(list(samples.values())), bandwidth)
    curves = {name: gaussian_density(values, grid, bandwidth) for name, values in samples.items()}
    scale = OVERLAP / max(float(curve.max()) for curve in curves.values())
    order = sorted(names, key=lambda name: float(np.median(samples[name])))
    ridges = [
        make_ridge(name, rank, samples[name], curves[name] * scale, grid, band, setup.style.palette.subject)
        for rank, name in enumerate(order)
    ]
    left, right = float(grid[0]), float(grid[-1])
    ticks = tuple(tick for tick in nice_limits(grid, padding=0.0).ticks if left <= tick <= right)
    room = (right - left) * SHARE_ROOM if band is not None else 0.0
    return (draw_matplotlib if setup.backend == "matplotlib" else draw_grammar)(
        setup, grid, ridges, shown, band_title, (left, right + room, ticks)
    )


def make_ridge(
    name: str,
    rank: int,
    values: np.ndarray,
    scaled: np.ndarray,
    grid: np.ndarray,
    band: tuple[float, float] | None,
    colour: str,
) -> Ridge:
    """One group's ridge.

    Args:
        name: The group's name.
        rank: Position from the bottom, by median.
        values: The group's values.
        scaled: The density already scaled to rows.
        grid: The positions at which the density was evaluated.
        band: The region that matters, or ``None``.
        colour: The ridge colour.

    Returns:
        The ridge.
    """
    median = float(np.median(values))
    share = None if band is None else float(np.mean((values >= band[0]) & (values <= band[1])))
    return Ridge(name, float(rank), scaled, median, float(np.interp(median, grid, scaled)), share, colour)


def share_text(share: float | None) -> str:
    """A share as a whole percent.

    Args:
        share: A fraction between 0 and 1, or ``None``.

    Returns:
        The text, empty for ``None``.

    Examples:
        >>> share_text(0.4321), share_text(None)
        ('43%', '')
    """
    return "" if share is None else f"{share * 100:.0f}%"


def draw_grammar(
    setup: ChartSetup,
    grid: np.ndarray,
    ridges: list[Ridge],
    shown: Any,
    band_title: str,
    limits: tuple[float, float, tuple[float, ...]],
) -> Any:
    """Build the ridgeline with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        grid: The horizontal positions.
        ridges: The ridges, lowest first.
        shown: The annotations holding the band.
        band_title: The header of the column of shares.
        limits: The left and right limits and the ticks.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    top = len(ridges) - 1 + OVERLAP + HEADER_LIFT
    plot = grammar.ggplot()
    for layer in span_layers(grammar, style, shown, -0.2, top):
        plot = plot + layer
    for ridge in reversed(ridges):  # the top ridge first, so that a lower one is drawn in front
        curve = pd.DataFrame({"x": grid, "low": ridge.baseline, "high": ridge.baseline + ridge.density})
        plot = plot + grammar.geom_ribbon(
            grammar.aes(x="x", ymin="low", ymax="high"),
            data=curve,
            fill=palette.wash(ridge.colour, FILL_SHARE),
            alpha=1.0,
            size=0,
        )
        outline = curve[curve["high"] - curve["low"] > TAIL]
        plot = plot + grammar.geom_line(
            grammar.aes(x="x", y="high"),
            data=outline,
            color=palette.background,
            size=grammar.line_size(style.subject_width * 1.8),
        )
        plot = plot + grammar.geom_line(
            grammar.aes(x="x", y="high"), data=outline, color=ridge.colour, size=grammar.line_size(style.subject_width)
        )
        rule = pd.DataFrame({"x": [ridge.median], "low": [ridge.baseline], "high": [ridge.baseline + ridge.height]})
        plot = plot + grammar.geom_segment(
            grammar.aes(x="x", xend="x", y="low", yend="high"),
            data=rule,
            color=palette.ink,
            linetype="dashed",
            size=grammar.line_size(style.context_width),
        )
    if shown.spans:
        texts = pd.DataFrame(
            {
                "x": limits[1],
                "y": [ridge.baseline + 0.1 for ridge in ridges] + [len(ridges) - 1 + HEADER_LIFT + 0.5],
                "text": [share_text(ridge.share) for ridge in ridges] + [band_title],
            }
        )
        plot = plot + grammar.value_label(
            grammar.aes(x="x", y="y", label="text"), texts, palette.ink, style.label_size, style.font, align="right"
        )
    plot = plot + grammar.scale_y_continuous(
        limits=(-0.2, top),
        breaks=[ridge.baseline for ridge in ridges],
        labels=capitalised([ridge.name for ridge in ridges]),
    )
    plot = plot + grammar.scale_x_continuous(limits=(limits[0], limits[1]), breaks=list(limits[2]))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(
    setup: ChartSetup,
    grid: np.ndarray,
    ridges: list[Ridge],
    shown: Any,
    band_title: str,
    limits: tuple[float, float, tuple[float, ...]],
) -> Any:
    """Build the ridgeline with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        grid: The horizontal positions.
        ridges: The ridges, lowest first.
        shown: The annotations holding the band.
        band_title: The header of the column of shares.
        limits: The left and right limits and the ticks.

    Returns:
        A matplotlib figure.
    """
    from pweza.engines import pyplot

    style = setup.style
    palette = style.palette
    top = len(ridges) - 1 + OVERLAP + HEADER_LIFT
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        draw_spans_matplotlib(axes, style, shown)
        for ridge in reversed(ridges):
            upper = ridge.baseline + ridge.density
            outline = np.where(ridge.density > TAIL, upper, np.nan)
            axes.fill_between(
                grid, ridge.baseline, upper, color=palette.wash(ridge.colour, FILL_SHARE), linewidth=0, zorder=2
            )
            axes.plot(grid, outline, color=palette.background, linewidth=style.subject_width * 1.8, zorder=2)
            axes.plot(grid, outline, color=ridge.colour, linewidth=style.subject_width, zorder=2)
            axes.plot(
                [ridge.median, ridge.median],
                [ridge.baseline, ridge.baseline + ridge.height],
                color=palette.ink,
                linestyle="--",
                linewidth=style.context_width,
                zorder=2,
            )
        if shown.spans:
            for ridge in ridges:
                axes.text(
                    limits[1],
                    ridge.baseline + 0.1,
                    share_text(ridge.share),
                    ha="right",
                    va="center",
                    fontsize=style.label_size,
                    color=palette.ink,
                )
            axes.text(
                limits[1],
                len(ridges) - 1 + HEADER_LIFT + 0.5,
                band_title,
                ha="right",
                va="center",
                fontsize=style.label_size,
                color=palette.ink,
            )
        axes.set_ylim(-0.2, top)
        axes.set_yticks([ridge.baseline for ridge in ridges], capitalised([ridge.name for ridge in ridges]))
        axes.set_xlim(limits[0], limits[1])
        axes.set_xticks(list(limits[2]))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
