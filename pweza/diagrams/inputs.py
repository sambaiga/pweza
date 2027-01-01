"""The sketch of the lanes of inputs at a forecast origin, drawn with matplotlib."""

from collections.abc import Sequence

import numpy as np

from pweza.diagrams.badges import draw_badge
from pweza.diagrams.captions import draw_label, tone_colour
from pweza.diagrams.components import Box
from pweza.diagrams.icons import draw_icon
from pweza.diagrams.lines import draw_line
from pweza.diagrams.origins import FOOTER_HEIGHT, HEADER_HEIGHT, ROW_HEIGHT, Input
from pweza.diagrams.rendering import Sketch
from pweza.diagrams.shapes import role_colour, role_tint
from pweza.diagrams.sheet import Canvas

TEXT_SHARE = 0.32  # share of the width for the icons and names
WINDOW_SHARE = 0.4  # share of the width of the panels that lies before the origin
PANEL_HEIGHT = 0.62  # inches
CURVE_POINTS = 160
ICON_SIZE = 12.0  # points


def wave(index: int, position: np.ndarray) -> np.ndarray:
    """A wave that differs from lane to lane, between -1 and 1, standing for an input.

    Args:
        index: The lane, from the top.
        position: Positions across the panels, from 0 to 1.

    Returns:
        The values.

    Examples:
        >>> wave(0, np.linspace(0, 1, 5)).shape
        (5,)
    """
    if index == 0:
        return 0.7 * np.sin(2 * np.pi * 7 * position) ** 3 + 0.3 * np.sin(2 * np.pi * 3 * position)
    cycles = (2.5, 3.5, 2.0, 1.5)[(index - 1) % 4]
    return np.sin(2 * np.pi * cycles * position + index)


def draw_header(sheet: Canvas, box: Box, window: str, horizon: str, origin_name: str) -> tuple[float, float, float]:
    """Draw the legend, the brackets over the window and the horizon, and the clock at the origin.

    Args:
        sheet: The canvas.
        box: The region.
        window: Name of the span before the origin.
        horizon: Name of the span after the origin.
        origin_name: Name of the origin.

    Returns:
        The left edge of the panels, the place of the origin and the right edge of the panels, in axes units.
    """
    left, bottom, width, height = box
    axes, style, inch = sheet.axes, sheet.style, sheet.scale
    first = left + TEXT_SHARE * width
    last = left + width
    origin = first + WINDOW_SHARE * (last - first)
    top = bottom + height
    bracket = top - 0.18 * inch
    for start, end, name in ((first, origin - 0.03 * inch, window), (origin + 0.03 * inch, last, horizon)):
        draw_line(axes, style, (start, bracket), (end, bracket), width=0.8)
        for x in (start, end):
            draw_line(axes, style, (x, bracket - 0.05 * inch), (x, bracket + 0.05 * inch), width=0.8)
        draw_label(
            axes,
            style,
            ((start + end) / 2, bracket + 0.09 * inch),
            name,
            size=-2.0,
            bold=True,
            align="center",
            valign="bottom",
        )
    clock = (origin, top - 0.52 * inch)
    draw_badge(axes, style, clock, "clock-fill", role="muted", filled=False, radius=0.12 * inch, scale=inch)
    draw_label(axes, style, (origin + 0.2 * inch, clock[1]), origin_name, size=-2.0, bold=True)
    return first, origin, last


def draw_lane(
    sheet: Canvas, lane: Input, index: int, top: float, edges: tuple[float, float, float], text_left: float
) -> None:
    """Draw one lane: its icon and names at the left and its panels and curve at the right.

    Args:
        sheet: The canvas.
        lane: The lane.
        index: Its place from the top.
        top: Upper edge of the lane, in axes units.
        edges: Left edge of the panels, the origin and the right edge of the panels.
        text_left: Left edge of the icons and names.
    """
    axes, style, inch = sheet.axes, sheet.style, sheet.scale
    first, origin, last = edges
    subject, muted = role_colour(style, "subject"), tone_colour(style, "muted")
    middle = top - ROW_HEIGHT * inch / 2
    half = PANEL_HEIGHT * inch / 2
    draw_icon(axes, (text_left + 0.12 * inch, middle), lane.icon, ICON_SIZE, subject)
    draw_label(
        axes, style, (text_left + 0.4 * inch, middle + 0.1 * inch), lane.name, size=-1.5, bold=True, valign="bottom"
    )
    draw_label(
        axes, style, (text_left + 0.4 * inch, middle + 0.06 * inch), lane.note, tone="muted", size=-3.0, valign="top"
    )
    gap = 0.03 * inch
    spans = (("before", first, origin - gap, lane.before), ("after", origin + gap, last, lane.after))
    for name, start, end, state in spans:
        if state == "none":
            continue
        seen = state in ("seen", "forecast")
        tint = role_tint(style, "subject", 0.86) if seen else role_tint(style, "grey", 0.93)
        axes.fill_between([start, end], [middle - half] * 2, [middle + half] * 2, color=tint, linewidth=0, zorder=1)
        edge = subject if seen else muted
        axes.plot(
            [start, end, end, start, start],
            [middle - half, middle - half, middle + half, middle + half, middle - half],
            color=edge,
            linewidth=0.5,
            alpha=0.5,
            zorder=1,
        )
        share = np.linspace(0, 1, CURVE_POINTS)
        x = first + (last - first) * share
        keep = (x >= start) & (x <= end)
        y = middle + 0.14 * half + 0.42 * half * wave(index, share)
        heavy = index == 0 and name == "before"
        colour = tone_colour(style, "ink") if heavy else subject if seen else muted
        dashed = state in ("forecast", "unseen")
        axes.plot(
            x[keep],
            y[keep],
            color=colour,
            linewidth=2.0 if heavy else 1.3,
            linestyle=(0, (3, 2)) if dashed else "solid",
            zorder=3,
        )
        if name == "after" and lane.after_note:
            draw_label(
                axes,
                style,
                (end - 0.06 * inch, middle - half + 0.05 * inch),
                lane.after_note,
                tone="muted",
                size=-3.0,
                align="right",
                valign="bottom",
            )


def information_sketch(inputs: Sequence[Input], window: str, horizon: str, origin_name: str) -> Sketch:
    """A function that draws the lanes of inputs, the window, the horizon and the origin into a region.

    Args:
        inputs: The kinds of input from the top.
        window: Name of the span before the origin.
        horizon: Name of the span after the origin.
        origin_name: Name of the origin.

    Returns:
        The sketch, for the ``sketches`` argument of ``render``.

    Examples:
        >>> callable(information_sketch([], "W", "H", "t"))
        True
    """

    def sketch(sheet: Canvas, box: Box) -> None:
        """Draw the lanes into the box of their region.

        Args:
            sheet: The canvas.
            box: Left, bottom, width and height of the region.
        """
        axes, style, inch = sheet.axes, sheet.style, sheet.scale
        edges = draw_header(sheet, box, window, horizon, origin_name)
        left, bottom, _, height = box
        top = bottom + height - HEADER_HEIGHT * inch
        for index, lane in enumerate(inputs):
            draw_lane(sheet, lane, index, top - index * ROW_HEIGHT * inch, edges, left)
        floor = bottom + FOOTER_HEIGHT * inch
        draw_line(axes, style, (edges[1], floor), (edges[1], bottom + height - 0.66 * inch), role=None, width=1.6)
        axes.annotate(
            "",
            xy=(edges[2], bottom + 0.12 * inch),
            xytext=(edges[0], bottom + 0.12 * inch),
            arrowprops={"arrowstyle": "-|>", "color": tone_colour(style, "muted"), "lw": 0.8},
            zorder=2,
        )
        draw_label(
            axes, style, (edges[0] - 0.1 * inch, bottom + 0.12 * inch), "Time", tone="muted", size=-3.0, align="right"
        )

    return sketch
