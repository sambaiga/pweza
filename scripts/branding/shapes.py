"""Geometry shared by the pweza mark: Bezier curves, tapered strokes and the scale of the drawing.

All coordinates are in a 120 by 120 drawing box with y growing downwards, so the same drawing scales to any size.
"""

from matplotlib.axes import Axes
import numpy as np

BOX = 120
CENTRE = BOX / 2


def bezier(points: list[tuple[float, float]], samples: int = 40) -> np.ndarray:
    """Points along a cubic Bezier curve.

    Args:
        points: The four control points.
        samples: Number of points to return.

    Returns:
        An array of shape ``(samples, 2)``.
    """
    start, first, second, end = (np.array(point, dtype=float) for point in points)
    fraction = np.linspace(0, 1, samples)[:, None]
    remaining = 1 - fraction
    return (
        remaining**3 * start
        + 3 * remaining**2 * fraction * first
        + 3 * remaining * fraction**2 * second
        + fraction**3 * end
    )


def tapered(centre_line: np.ndarray, start_width: float, end_width: float) -> np.ndarray:
    """The outline of a stroke that narrows from ``start_width`` to ``end_width`` along a centre line.

    Args:
        centre_line: Points of the centre line, shape ``(n, 2)``.
        start_width: Width at the first point.
        end_width: Width at the last point.

    Returns:
        The closed outline, shape ``(2 * n, 2)``.
    """
    tangent = np.gradient(centre_line, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
    progress = np.linspace(0, 1, len(centre_line))[:, None]
    half = (start_width + (end_width - start_width) * progress**0.85) / 2
    return np.vstack([centre_line + normal * half, (centre_line - normal * half)[::-1]])


def points_per_unit(axes: Axes) -> float:
    """Points per data unit, so line widths follow the scale of the drawing.

    Args:
        axes: The axes of the drawing.

    Returns:
        Points per unit of the horizontal axis.

    Raises:
        ValueError: If the axes are not attached to a figure.
    """
    figure = axes.get_figure(root=True)
    if figure is None:
        raise ValueError("the axes are not attached to a figure")
    width_inches = figure.get_size_inches()[0] * axes.get_position().width
    low, high = axes.get_xlim()
    return 72 * width_inches / (high - low)
