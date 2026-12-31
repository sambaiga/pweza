"""Gradient fills drawn as many thin vector bands, so a figure stays vector in SVG and PDF."""

from matplotlib.axes import Axes
from matplotlib.patches import Rectangle

from pweza.colour import ramp

GRADIENT_STEPS = 64


def draw_gradient(
    axes: Axes,
    box: tuple[float, float, float, float],
    start: str,
    end: str,
    *,
    vertical: bool = True,
    steps: int = GRADIENT_STEPS,
    zorder: int = 0,
) -> None:
    """Fill a rectangle with a gradient between two colours, mixed in OKLab.

    The gradient is a stack of narrow rectangles, so it stays vector and never rasterises; it also leaves the axes
    limits as they were, which an image would not.

    Args:
        axes: The canvas axes.
        box: Left, bottom, width and height, in axes units.
        start: Colour at the bottom (vertical) or the left (horizontal).
        end: Colour at the top or the right.
        vertical: Whether the colour changes upwards, as for a sky, rather than across.
        steps: Number of bands, at least 2.
        zorder: Drawing order.

    Raises:
        ValueError: If ``steps`` is below 2.
    """
    if steps < 2:
        raise ValueError("a gradient needs at least two steps")
    left, bottom, width, height = box
    for index, colour in enumerate(ramp(start, end, steps)):
        low, high = index / steps, (index + 1) / steps
        cell = (
            (left, bottom + low * height, width, (high - low) * height)
            if vertical
            else (left + low * width, bottom, (high - low) * width, height)
        )
        axes.add_patch(Rectangle(cell[:2], cell[2], cell[3], facecolor=colour, edgecolor="none", zorder=zorder))
