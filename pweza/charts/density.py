"""The density chart: a filled density curve for each group, with its median marked and the group named on it."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import nice_limits
from pweza.charts.preparation import ChartSetup, capitalised, check_columns, column_title, prepare
from pweza.densities import density_grid, gaussian_density
from pweza.engines.grammar import Grammar
from pweza.style import Style

MINIMUM_VALUES = 2  # a density needs at least two values
FILL_SHARE = 0.8  # how pale the fill under a curve is
POINTS_PER_INCH = 72.0
LABEL_CHARACTER = 0.6  # the width of a character as a share of the text size
LABEL_LIFT = 0.06  # how far a label sits above its curve's peak, as a share of the tallest peak
HEADROOM = 1.35  # the vertical range above the tallest peak, for the labels
MEDIAN_WEIGHT = 1.6  # the median line's weight, in context widths


@dataclass(frozen=True, slots=True)
class Curve:
    """One group's density.

    Attributes:
        name: The group's name.
        colour: The curve colour.
        ink: The colour of its label, dark enough to read.
        density: The density at each grid position.
        median: The group's median.
        height: The density at the median.
        peak_at: The grid position of the highest density.
        peak: The highest density.
        label: The text written beside the curve.
    """

    name: str
    colour: str
    ink: str
    density: np.ndarray
    median: float
    height: float
    peak_at: float
    peak: float
    label: str


def density(
    frame: pd.DataFrame,
    value: str,
    *,
    by: str | None = None,
    unit: str = "",
    bandwidth: float | None = None,
    medians: bool = True,
    colours: list[str] | None = None,
    title: str | None = None,
    subtitle: str | None = None,
    source: str | None = None,
    xlabel: str | None = None,
    size: str | float = "column",
    aspect: float | None = None,
    backend: str | None = None,
    style: str | Style | None = None,
) -> Any:
    """Draw the distribution of ``value`` as a filled density curve for each group, with the median marked and named.

    Each group gets a pale fill, a curve in its colour and a dashed line at its median. The groups are named on the
    figure, beside their peaks, with the median written out, so the figure has no legend. The vertical axis is left
    out because a density has no reading of its own; the areas are comparable, the heights are not in units.

    Args:
        frame: One row for each observation.
        value: Column of the values.
        by: Column naming the groups; one curve when omitted.
        unit: The unit written after a median, such as ``"kW"``.
        bandwidth: The kernel's standard deviation; Silverman's rule for each group when omitted.
        medians: Whether to mark each median with a dashed line and write it in the label.
        colours: Hex colours in order of first appearance; the palette categories when omitted.
        title: The figure title.
        subtitle: A line under the title that says what is plotted, or ``None`` for none.
        source: Where the data come from, written under the plot after ``Source:``, or ``None`` for none.
        xlabel: The horizontal axis title; the capitalised column name by default, ``""`` to hide it.
        size: A size name or a fraction of the text width.
        aspect: Width over height of the plotting area; the style's ``cloud`` aspect when omitted.
        backend: ``"letsplot"``, ``"plotnine"`` or ``"matplotlib"``; the current engine when omitted.
        style: A preset name or ``Style``; the current style when omitted.

    Returns:
        The engine's own figure.

    Raises:
        MissingColumnError: If a named column is not in the frame.
        ValueError: If a group has fewer than two finite values; the message names the group.
    """
    check_columns(frame, {"value": value, "by": by})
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
    )
    palette = setup.style.palette
    names = list(dict.fromkeys(frame[by].astype(str))) if by else [""]
    chosen = list(colours) if colours else list(palette.categories(max(len(names), 1)))
    groups = [frame[frame[by].astype(str) == name][value] if by else frame[value] for name in names]
    grid = density_grid(np.concatenate([group.dropna().to_numpy() for group in groups]), bandwidth)
    curves = [
        make_curve(name, group, grid, colour, palette.readable(colour), bandwidth, unit, medians)
        for name, group, colour in zip(names, groups, chosen, strict=False)
    ]
    top = max(curve.peak for curve in curves) * HEADROOM
    sides = label_sides(curves)
    left, right = label_reach(setup, grid, curves, sides)
    ticks = tuple(tick for tick in nice_limits(grid, padding=0.0).ticks if left <= tick <= right)
    axis = Axis(left, right, ticks, top)
    draw = draw_matplotlib if setup.backend == "matplotlib" else draw_grammar
    return draw(setup, grid, curves, sides, axis, medians)


def make_curve(
    name: str,
    group: pd.Series,
    grid: np.ndarray,
    colour: str,
    ink: str,
    bandwidth: float | None,
    unit: str,
    medians: bool,
) -> Curve:
    """One group's density, median and label.

    Args:
        name: The group's name; empty for a single curve.
        group: The group's values.
        grid: The positions at which to evaluate the density.
        colour: The curve colour.
        ink: The label colour.
        bandwidth: The kernel's standard deviation, or ``None`` for Silverman's rule.
        unit: The unit written after the median.
        medians: Whether the label states the median.

    Returns:
        The curve.
    """
    values = group.dropna().to_numpy(dtype=float)
    if values.size < MINIMUM_VALUES:
        who = f"the group {name!r}" if name else "the sample"
        raise ValueError(f"{who} has {values.size} finite values; a density needs at least {MINIMUM_VALUES}")
    curve = gaussian_density(values, grid, bandwidth)
    median = float(np.median(values))
    height = float(np.interp(median, grid, curve))
    text = capitalised([name])[0] if name else ""
    if medians:
        note = f"(median {median:.3g}{' ' + unit if unit else ''})"
        text = f"{text}\n{note}" if text else note
    peak_at = float(grid[int(curve.argmax())])
    return Curve(name, colour, ink, curve, median, height, peak_at, float(curve.max()), text)


@dataclass(frozen=True, slots=True)
class Axis:
    """The axes of a density chart.

    Attributes:
        left: The left limit of the horizontal axis.
        right: The right limit of the horizontal axis.
        ticks: The horizontal ticks.
        top: The top of the vertical axis.
    """

    left: float
    right: float
    ticks: tuple[float, ...]
    top: float


def label_reach(setup: ChartSetup, grid: np.ndarray, curves: list[Curve], sides: list[str]) -> tuple[float, float]:
    """The horizontal limits that keep every label inside the plot.

    A label that ends at a peak extends to its left, one that starts there to its right; its width is taken as
    about half its size in points for each character of its longest line.

    Args:
        setup: Style, engine, size and the margins of the plotting area.
        grid: The horizontal positions.
        curves: The curves.
        sides: Where each label sits against its peak.

    Returns:
        The left and right limits.
    """
    shape = setup.panel
    span = float(grid[-1] - grid[0])
    plot_points = setup.width * (1 - shape.left - shape.right) * POINTS_PER_INCH
    left, right = float(grid[0]), float(grid[-1])
    for curve, side in zip(curves, sides, strict=True):
        width = (
            max(len(line) for line in curve.label.split("\n"))
            * setup.style.label_size
            * LABEL_CHARACTER
            * span
            / plot_points
        )
        if side == "right":
            left = min(left, curve.peak_at - width)
        elif side == "left":
            right = max(right, curve.peak_at + width)
        else:
            left, right = min(left, curve.peak_at - width / 2), max(right, curve.peak_at + width / 2)
    return left, right


def label_sides(curves: list[Curve]) -> list[str]:
    """Where each label sits against its peak, so that labels of neighbouring curves lean away from each other.

    Args:
        curves: The curves.

    Returns:
        ``"right"`` (the text ends at the peak) for the curves left of the middle one, ``"left"`` for the others, and
        ``"centre"`` for a single curve.
    """
    if len(curves) == 1:
        return ["centre"]
    order = sorted(range(len(curves)), key=lambda index: curves[index].peak_at)
    sides = ["left"] * len(curves)
    for rank, index in enumerate(order):
        sides[index] = "right" if rank < len(curves) / 2 else "left"
    return sides


def draw_grammar(
    setup: ChartSetup, grid: np.ndarray, curves: list[Curve], sides: list[str], axis: Axis, medians: bool
) -> Any:
    """Build the density chart with lets-plot or plotnine.

    Args:
        setup: Style, engine, size and titles.
        grid: The horizontal positions.
        curves: The curves to draw.
        sides: Where each label sits against its peak.
        axis: The limits and ticks.
        medians: Whether to draw the median lines.

    Returns:
        The finished plot.
    """
    grammar = Grammar(setup.backend)
    style = setup.style
    palette = style.palette
    plot = grammar.ggplot()
    lift = max(curve.peak for curve in curves) * LABEL_LIFT
    for curve, side in zip(curves, sides, strict=True):
        shown = pd.DataFrame({"x": grid, "y": curve.density, "zero": 0.0})
        plot = plot + grammar.geom_ribbon(
            grammar.aes(x="x", ymin="zero", ymax="y"),
            data=shown,
            fill=palette.wash(curve.colour, FILL_SHARE),
            alpha=1.0,
            size=0,
        )
        plot = plot + grammar.geom_line(
            grammar.aes(x="x", y="y"), data=shown, color=curve.colour, size=grammar.line_size(style.subject_width)
        )
        if medians:
            rule = pd.DataFrame({"x": [curve.median], "y": [0.0], "top": [curve.height]})
            plot = plot + grammar.geom_segment(
                grammar.aes(x="x", xend="x", y="y", yend="top"),
                data=rule,
                color=curve.colour,
                linetype="dashed",
                size=grammar.line_size(style.context_width * MEDIAN_WEIGHT),
            )
        note = pd.DataFrame({"x": [curve.peak_at], "y": [curve.peak + lift], "text": [curve.label]})
        plot = plot + grammar.end_label(
            grammar.aes(x="x", y="y", label="text"),
            note,
            curve.ink,
            style.label_size,
            style.font,
            palette.background,
            align=side,
        )
    plot = plot + grammar.scale_y_continuous(limits=(0, axis.top), breaks=[])
    plot = plot + grammar.scale_x_continuous(limits=(axis.left, axis.right), breaks=list(axis.ticks))
    return grammar.finish(plot, style, setup.titles, setup.width, setup.height, legend=False)


def draw_matplotlib(
    setup: ChartSetup, grid: np.ndarray, curves: list[Curve], sides: list[str], axis: Axis, medians: bool
) -> Any:
    """Build the density chart with matplotlib.

    Args:
        setup: Style, engine, size and titles.
        grid: The horizontal positions.
        curves: The curves to draw.
        sides: Where each label sits against its peak.
        axis: The limits and ticks.
        medians: Whether to draw the median lines.

    Returns:
        A matplotlib figure.
    """
    from matplotlib.patheffects import withStroke

    from pweza.engines import pyplot

    style = setup.style
    lift = max(curve.peak for curve in curves) * LABEL_LIFT
    with pyplot.styled_figure(style, setup.width, setup.height, setup.panel) as (figure, axes):
        for curve, side in zip(curves, sides, strict=True):
            axes.fill_between(
                grid, 0, curve.density, color=style.palette.wash(curve.colour, FILL_SHARE), linewidth=0, zorder=1
            )
            axes.plot(grid, curve.density, color=curve.colour, linewidth=style.subject_width, zorder=3)
            if medians:
                axes.plot(
                    [curve.median, curve.median],
                    [0, curve.height],
                    color=curve.colour,
                    linestyle="--",
                    linewidth=style.context_width * MEDIAN_WEIGHT,
                    zorder=2,
                )
            axes.text(
                curve.peak_at,
                curve.peak + lift,
                curve.label,
                ha={"left": "left", "centre": "center", "right": "right"}[side],
                va="bottom",
                fontsize=style.label_size,
                color=curve.ink,
                path_effects=[withStroke(linewidth=2.5, foreground=style.palette.background)],
                zorder=5,
            )
        axes.set_ylim(0, axis.top)
        axes.set_yticks([])
        axes.set_xlim(axis.left, axis.right)
        axes.set_xticks(list(axis.ticks))
        pyplot.apply_titles(axes, setup.titles, style)
    return figure
