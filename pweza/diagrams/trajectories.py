"""The sketch of a series and its forecasts for the direct and the recursive strategy, drawn with matplotlib."""

from dataclasses import dataclass
import itertools

import numpy as np

from pweza.diagrams.badges import draw_badge
from pweza.diagrams.captions import draw_label, tone_colour
from pweza.diagrams.components import Box
from pweza.diagrams.lines import draw_line
from pweza.diagrams.rendering import Sketch
from pweza.diagrams.shapes import role_colour
from pweza.diagrams.sheet import Canvas

ORIGIN = 0.33  # the forecast origin, as a share of the time axis
END = 0.8  # the last horizon
CURVE_FLOOR = 0.42  # height of the lowest value of the series, as a share of the sketch
CURVE_RANGE = 0.7
ROW_TOP = 0.34
ROW_STEP = 0.062
BASELINE = 0.065
SMALL_BADGE = 0.085  # inches
DRIFT = 0.14  # how far the recursive forecast has drifted from the outcome at the last horizon
OBSERVED_WIDTH = 1.9  # points
FORECAST_WIDTH = 1.6
OUTCOME_WIDTH = 0.9
MARKER_SIZE = 6.5
BAND_TINT = 0.78


def bump(position: np.ndarray, centre: float, spread: float) -> np.ndarray:
    """A smooth bump of height one around a centre.

    Args:
        position: Positions on the time axis.
        centre: Position of the top of the bump.
        spread: Half width of the bump.

    Returns:
        The heights.

    Examples:
        >>> float(bump(np.array([0.5]), 0.5, 0.1)[0])
        1.0
    """
    return np.exp(-(((position - centre) / spread) ** 2))


def series(position: np.ndarray) -> np.ndarray:
    """A smooth series that rises, falls and rises again, standing for a load.

    Args:
        position: Positions on the time axis, from 0 to 1.

    Returns:
        The values, between 0.3 and 0.7.

    Examples:
        >>> float(series(np.array([0.47]))[0]) > float(series(np.array([0.2]))[0])
        True
    """
    return (
        0.3
        + 0.36 * bump(position, 0.07, 0.035)
        + 0.07 * bump(position, 0.27, 0.04)
        + 0.38 * bump(position, 0.47, 0.04)
        + 0.12 * bump(position, 0.72, 0.045)
    )


def forecast_series(position: np.ndarray, kind: str) -> np.ndarray:
    """The forecast after the origin: close to the outcome when direct, drifting away from it when recursive.

    Args:
        position: Positions on the time axis, from the origin to the last horizon.
        kind: ``"direct"`` or ``"recursive"``.

    Returns:
        The forecast values.

    Examples:
        >>> at_end = np.array([END])
        >>> float(forecast_series(at_end, "recursive")[0] - series(at_end)[0]) > 0.1
        True
    """
    progress = (position - ORIGIN) / (END - ORIGIN)
    if kind == "recursive":
        return series(position) + DRIFT * progress**1.6
    return series(position) + 0.012 * np.sin(9 * position)


def horizon_positions(horizons: int) -> np.ndarray:
    """The positions on the time axis of the steps ahead, equally spaced from the origin to the last horizon.

    Args:
        horizons: Number of steps ahead.

    Returns:
        One position per step.

    Examples:
        >>> horizon_positions(2).round(3).tolist()
        [0.565, 0.8]
    """
    return ORIGIN + (END - ORIGIN) * np.arange(1, horizons + 1) / horizons


@dataclass(frozen=True, slots=True)
class Frame:
    """Where the time axis and the heights of a sketch fall in the axes' units.

    Attributes:
        left: Left edge of the region.
        bottom: Bottom edge of the region.
        width: Width of the region.
        height: Height of the region.
    """

    left: float
    bottom: float
    width: float
    height: float

    @property
    def axis_left(self) -> float:
        """Where the vertical axis stands."""
        return self.left + 0.05 * self.width

    def across(self, position: float) -> float:
        """The horizontal place of a position on the time axis.

        Args:
            position: Position from 0 to 1.

        Returns:
            The place, in axes units.
        """
        return self.axis_left + 0.93 * self.width * position

    def up(self, value: float) -> float:
        """The height of a value of the series.

        Args:
            value: Value of the series, from 0.3 to 0.7.

        Returns:
            The height, in axes units.
        """
        return self.bottom + self.height * (CURVE_FLOOR + CURVE_RANGE * value)

    def drop(self, share: float) -> float:
        """A height given as a share of the region.

        Args:
            share: Share from 0 at the bottom to 1 at the top.

        Returns:
            The height, in axes units.
        """
        return self.bottom + self.height * share

    def across_all(self, positions: np.ndarray) -> np.ndarray:
        """The horizontal places of several positions.

        Args:
            positions: Positions from 0 to 1.

        Returns:
            The places, in axes units.
        """
        return self.axis_left + 0.93 * self.width * positions

    def up_all(self, values: np.ndarray) -> np.ndarray:
        """The heights of several values of the series.

        Args:
            values: Values of the series.

        Returns:
            The heights, in axes units.
        """
        return self.bottom + self.height * (CURVE_FLOOR + CURVE_RANGE * values)


def draw_axes(sheet: Canvas, frame: Frame) -> None:
    """Draw the two axes of the sketch and their names.

    Args:
        sheet: The canvas.
        frame: Where the sketch stands.
    """
    axes, style = sheet.axes, sheet.style
    corner = (frame.axis_left, frame.drop(BASELINE))
    draw_line(axes, style, corner, (frame.left + frame.width, corner[1]), width=0.8)
    draw_line(axes, style, corner, (frame.axis_left, frame.drop(0.96)), width=0.8)
    draw_label(axes, style, (frame.left, frame.drop(0.66)), "Load", tone="muted", size=-3.0)
    axes.texts[-1].set_rotation(90)
    middle = frame.left + frame.width / 2
    draw_label(axes, style, (middle, frame.bottom), "Time", tone="muted", size=-3.0, align="center", valign="bottom")


def draw_series(sheet: Canvas, frame: Frame, kind: str, horizons: int) -> np.ndarray:
    """Draw the observed series, the outcome, the forecast and its markers, and name them.

    Args:
        sheet: The canvas.
        frame: Where the sketch stands.
        kind: ``"direct"`` or ``"recursive"``.
        horizons: Number of steps ahead.

    Returns:
        The heights of the forecast at the steps ahead, as values of the series.
    """
    axes, style, inch = sheet.axes, sheet.style, sheet.scale
    ink, muted = tone_colour(style, "ink"), tone_colour(style, "muted")
    subject = role_colour(style, "subject")
    before, after = np.linspace(0, ORIGIN, 80), np.linspace(ORIGIN, END, 120)
    forecast = forecast_series(after, kind)
    steps = horizon_positions(horizons)
    marks = forecast_series(steps, kind)
    axes.plot(frame.across_all(before), frame.up_all(series(before)), color=ink, linewidth=OBSERVED_WIDTH, zorder=3)
    axes.plot(
        frame.across_all(after),
        frame.up_all(series(after)),
        color=muted,
        linewidth=OUTCOME_WIDTH,
        linestyle=(0, (3, 2)),
        zorder=3,
    )
    axes.plot(frame.across_all(after), frame.up_all(forecast), color=subject, linewidth=FORECAST_WIDTH, zorder=4)
    outcome_end = float(series(np.array([END]))[0])
    label_x = frame.across(END) + 0.02 * frame.width
    if kind == "recursive":
        band = after >= steps[0]
        axes.fill_between(
            frame.across_all(after[band]),
            frame.up_all(series(after[band])),
            frame.up_all(forecast[band]),
            color=muted,
            alpha=0.18,
            linewidth=0,
            zorder=1,
        )
        middle = (frame.up(float(forecast[-1])) + frame.up(outcome_end)) / 2
        draw_label(axes, style, (label_x, middle), "Error\naccumulates", size=-2.5)
    axes.plot(
        frame.across_all(steps),
        frame.up_all(marks),
        linestyle="none",
        marker="o",
        markersize=MARKER_SIZE,
        markerfacecolor=style.palette.background,
        markeredgecolor=subject,
        markeredgewidth=1.3,
        zorder=5,
    )
    origin_height = frame.up(float(series(np.array([ORIGIN]))[0]))
    draw_badge(
        axes, style, (frame.across(ORIGIN), origin_height), "clock-fill", role="muted", radius=0.12 * inch, scale=inch
    )
    top = frame.up(float(marks[-1])) + 0.025 * frame.height
    draw_label(axes, style, (label_x, top), "Forecast", tone="subject", size=-2.5, bold=True, valign="bottom")
    low = frame.up(outcome_end) - 0.035 * frame.height
    draw_label(axes, style, (label_x, low), "Outcome", tone="muted", size=-2.5, valign="top")
    peak = (frame.across(0.07), frame.up(0.7) + 0.02 * frame.height)
    draw_label(axes, style, peak, "Observed", size=-2.5, bold=True, align="center", valign="bottom")
    return marks


def draw_direct(sheet: Canvas, frame: Frame, horizons: int, marks: np.ndarray) -> None:
    """Draw one span from the origin to each horizon, ending in a model.

    Args:
        sheet: The canvas.
        frame: Where the sketch stands.
        horizons: Number of steps ahead.
        marks: The forecast at each step, as values of the series.
    """
    axes, style, inch = sheet.axes, sheet.style, sheet.scale
    subject = role_colour(style, "subject")
    start = frame.across(ORIGIN)
    rows = [frame.drop(ROW_TOP - ROW_STEP * index) for index in range(horizons)]
    for row, step, mark in zip(rows, horizon_positions(horizons), marks, strict=True):
        end = frame.across(float(step))
        reach = (end, frame.up(float(mark)) - 0.03 * frame.height), (end, row + SMALL_BADGE * inch)
        draw_line(axes, style, reach[0], reach[1], dashed=True, width=0.6)
        draw_line(axes, style, (start, row), (end - SMALL_BADGE * inch, row), role="subject", width=1.0)
        axes.plot([start], [row], marker="o", markersize=3.2, color=subject, zorder=4)
        draw_badge(
            axes, style, (end, row), "gear-fill", role="subject", filled=False, radius=SMALL_BADGE * inch, scale=inch
        )
    margin = start - 0.04 * frame.width
    draw_label(axes, style, (margin, rows[0]), "Origin $t$", size=-2.5, bold=True, align="right")
    note = "Every span starts\nat the origin"
    draw_label(
        axes, style, (margin, rows[1] + 0.01 * frame.height), note, tone="muted", size=-3.0, align="right", valign="top"
    )


def draw_recursive(sheet: Canvas, frame: Frame, horizons: int, marks: np.ndarray) -> None:
    """Draw a row of hops, each starting from the forecast of the hop before.

    Args:
        sheet: The canvas.
        frame: Where the sketch stands.
        horizons: Number of steps ahead.
        marks: The forecast at each step, as values of the series.
    """
    axes, style, inch = sheet.axes, sheet.style, sheet.scale
    subject, ink = role_colour(style, "subject"), tone_colour(style, "ink")
    row = frame.drop(0.2)
    steps = horizon_positions(horizons)
    nodes = [frame.across(ORIGIN), *[frame.across(float(step)) for step in steps]]
    for first, second in itertools.pairwise(nodes):
        draw_line(axes, style, (first, row), (second, row), role="subject", width=1.0)
        middle = ((first + second) / 2, row)
        draw_badge(
            axes, style, middle, "arrow-repeat", role="subject", filled=False, radius=SMALL_BADGE * inch, scale=inch
        )
    axes.plot(nodes, [row] * len(nodes), linestyle="none", marker="o", markersize=3.2, color=subject, zorder=4)
    for step, mark in zip(steps[:-1], marks[:-1], strict=True):
        x = frame.across(float(step))
        arrow = {"arrowstyle": "-|>", "color": ink, "lw": 0.8, "shrinkA": 0, "shrinkB": 0}
        axes.annotate(
            "",
            xy=(x, row + 0.012 * frame.height),
            xytext=(x, frame.up(float(mark)) - 0.03 * frame.height),
            arrowprops=arrow,
            zorder=2,
        )
    margin = frame.across(ORIGIN) - 0.02 * frame.width
    draw_label(axes, style, (margin, row + 0.045 * frame.height), "Origin $t$", size=-2.5, bold=True, align="right")
    note = "Each hop starts from\nthe previous forecast"
    draw_label(
        axes, style, (margin, row - 0.02 * frame.height), note, tone="muted", size=-3.0, align="right", valign="top"
    )


def strategy_sketch(kind: str, horizons: int) -> Sketch:
    """A function that draws the series, the forecasts and the spans of a strategy into a region.

    Args:
        kind: ``"direct"`` or ``"recursive"``.
        horizons: Number of steps ahead.

    Returns:
        The sketch, for the ``sketches`` argument of ``render``.

    Examples:
        >>> callable(strategy_sketch("direct", 3))
        True
    """

    def sketch(sheet: Canvas, box: Box) -> None:
        """Draw the strategy into the box of its region.

        Args:
            sheet: The canvas.
            box: Left, bottom, width and height of the region.
        """
        frame = Frame(*box)
        draw_axes(sheet, frame)
        marks = draw_series(sheet, frame, kind, horizons)
        (draw_direct if kind == "direct" else draw_recursive)(sheet, frame, horizons, marks)

    return sketch
