"""Direct labels at the ends of lines: which text, where, in what colour, and room for them on the right."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from pweza.axes import AxisLimits, horizontal_ticks, nice_limits
from pweza.charts.preparation import ChartSetup, capitalised
from pweza.errors import UnsupportedFeatureError
from pweza.labels import CHARACTER_WIDTH, LABEL_OFFSET
from pweza.palette import Palette
from pweza.sizes import POINTS_PER_INCH

LABEL_LINE_HEIGHT = 1.3  # distance between two stacked labels, in label sizes
WIDENING_PASSES = 3  # a wider axis makes the gap in data units larger, which can move a label again
MAXIMUM_ROOM = 0.45  # the labels never take more than this share of the plot width


@dataclass(frozen=True, slots=True)
class EndLabel:
    """One label at the end of one series.

    Attributes:
        text: The series name as shown.
        x: Horizontal position, the last point of the series.
        y: Vertical position of the label, moved apart from its neighbours.
        colour: Label colour, darkened until it reads on the background.
    """

    text: str
    x: Any
    y: float
    colour: str


def separate(values: list[float], gap: float) -> list[float]:
    """Move values apart so that no two are closer than ``gap``, keeping their order and their mean.

    Args:
        values: Desired positions, in any order.
        gap: The smallest distance allowed between neighbours.

    Returns:
        The adjusted positions, in the order of ``values``.

    Raises:
        ValueError: If ``gap`` is negative.

    Examples:
        >>> separate([10.0, 10.2, 30.0], 1.0)
        [9.6, 10.6, 30.0]
    """
    if gap < 0:
        raise ValueError(f"gap must not be negative, got {gap}")
    if len(values) < 2:
        return list(values)
    order = np.argsort(values, kind="stable")
    placed = np.array(values, dtype=float)[order]
    for index in range(1, len(placed)):
        placed[index] = max(placed[index], placed[index - 1] + gap)
    groups_start = 0
    for index in range(1, len(placed) + 1):
        if index == len(placed) or placed[index] - placed[index - 1] > gap + 1e-12:
            wanted = np.array(values, dtype=float)[order][groups_start:index]
            placed[groups_start:index] += wanted.mean() - placed[groups_start:index].mean()
            groups_start = index
    result = np.empty_like(placed)
    result[order] = placed
    return [round(float(value), 10) for value in result]


def end_labels(
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    by: str,
    names: list[str],
    colours: list[str],
    palette: Palette,
    gap: float,
) -> list[EndLabel]:
    """The label of each series at its last point, moved apart so that none overlaps another.

    Args:
        frame: The data.
        horizontal: Horizontal axis column.
        vertical: Vertical axis column.
        by: Column naming the series.
        names: The series names in drawing order.
        colours: One colour per name.
        palette: The palette whose ``readable`` darkens a light colour for text.
        gap: The smallest distance between two labels, in data units.

    Returns:
        One label per series that has a point.

    Examples:
        >>> from pweza import OCEAN
        >>> data = pd.DataFrame({"x": [0, 1, 0, 1], "y": [1.0, 2.0, 5.0, 6.0], "s": ["a", "a", "b", "b"]})
        >>> [label.text for label in end_labels(data, "x", "y", "s", ["a", "b"], ["#000000"] * 2, OCEAN, 1.0)]
        ['A', 'B']
    """
    keyed = frame.assign(**{by: frame[by].astype(str)}).dropna(subset=[vertical])
    lasts = [(name, keyed[keyed[by] == name].sort_values(horizontal).tail(1)) for name in names]
    present = [(name, last, colour) for (name, last), colour in zip(lasts, colours, strict=True) if len(last)]
    spread = separate([float(last[vertical].iloc[0]) for _, last, _ in present], gap)
    return [
        EndLabel(capitalised([name])[0], last[horizontal].iloc[0], height, palette.readable(colour))
        for (name, last, colour), height in zip(present, spread, strict=True)
    ]


def label_gap(span: float, plot_height: float, points: float) -> float:
    """The distance between two stacked labels in data units, so that their text does not touch.

    Args:
        span: Height of the vertical axis in data units.
        plot_height: Height of the plotting area in points.
        points: The label size in points.

    Returns:
        The gap in data units.

    Examples:
        >>> round(label_gap(100.0, 100.0, 10.0), 1)
        13.0
    """
    return span * points * LABEL_LINE_HEIGHT / plot_height


def room_share(texts: list[str], plot_width: float, points: float) -> float:
    """The share of the plot width that the longest label needs to the right of the last point.

    Args:
        texts: The label texts.
        plot_width: Width of the plotting area in points.
        points: The label size in points.

    Returns:
        A share between 0 and ``MAXIMUM_ROOM``.

    Examples:
        >>> round(room_share(["Forecast"], 200.0, 8.0), 2)
        0.18
    """
    longest = max((len(text) for text in texts), default=0)
    return min((longest * CHARACTER_WIDTH * points + LABEL_OFFSET) / plot_width, MAXIMUM_ROOM)


def right_edge(frame: pd.DataFrame, horizontal: str, share: float) -> Any:
    """The horizontal position that leaves room on the right for the labels.

    Args:
        frame: The data.
        horizontal: The horizontal axis column, numeric or datetime.
        share: The share of the final plot width the labels take.

    Returns:
        The largest value plus the extent that makes the labels ``share`` of the widened axis; a timestamp for
        datetimes.
    """
    low, high = frame[horizontal].min(), frame[horizontal].max()
    return high + (high - low) * share / (1 - share)


@dataclass(frozen=True, slots=True)
class EndLabelPlan:
    """Everything a chart needs to draw direct labels.

    Attributes:
        labels: The labels, moved apart.
        limits: The vertical limits, widened when a label had to move outside them.
        right: The horizontal position that leaves room for the labels.
        ticks: Horizontal ticks inside the data, for a numeric axis; empty otherwise.
    """

    labels: tuple[EndLabel, ...]
    limits: AxisLimits
    right: Any
    ticks: tuple[float, ...]


def plan_end_labels(
    setup: ChartSetup,
    frame: pd.DataFrame,
    horizontal: str,
    vertical: str,
    by: str,
    names: list[str],
    colours: list[str],
    limits: AxisLimits,
) -> EndLabelPlan:
    """Place the direct labels of a chart and make room for them.

    Args:
        setup: Style, engine, size and the margins of the plotting area.
        frame: The data.
        horizontal: Horizontal axis column.
        vertical: Vertical axis column.
        by: Column naming the series.
        names: The series names in drawing order.
        colours: One colour per name.
        limits: The vertical limits before labels.

    Returns:
        The labels, the limits that hold them, the right edge and the horizontal ticks.

    Raises:
        UnsupportedFeatureError: If the horizontal column is text, so that there is no position to the right of
            the last category to make room at.
    """
    column = frame[horizontal]
    if not (pd.api.types.is_numeric_dtype(column) or pd.api.types.is_datetime64_any_dtype(column)):
        raise UnsupportedFeatureError(
            "label_ends needs a numeric or datetime horizontal axis; give legend=True for categories as text"
        )
    shape = setup.panel
    plot_height = setup.height * (1 - shape.bottom - shape.top) * POINTS_PER_INCH
    plot_width = setup.width * (1 - shape.left - shape.right) * POINTS_PER_INCH
    points = setup.style.label_size
    for _ in range(WIDENING_PASSES):
        gap = label_gap(limits.top - limits.bottom, plot_height, points)
        labels = end_labels(frame, horizontal, vertical, by, names, colours, setup.style.palette, gap)
        heights = [label.y for label in labels]
        if not heights or (limits.bottom <= min(heights) and max(heights) <= limits.top):
            break
        limits = nice_limits([limits.bottom, limits.top], heights)
    right = right_edge(frame, horizontal, room_share([label.text for label in labels], plot_width, points))
    numeric = pd.api.types.is_numeric_dtype(frame[horizontal])
    ticks = horizontal_ticks(frame[horizontal]) if numeric else ()
    return EndLabelPlan(tuple(labels), limits, right, ticks)
