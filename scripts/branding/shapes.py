"""Shapes of the pweza mark: the octopus mantle, tapered arms and the four pictogram cards they carry.

All coordinates are in a 120 by 120 drawing box with y growing downwards, so the same drawing scales to any size.
"""

from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from matplotlib.path import Path as OutlinePath
import numpy as np

BOX = 120
CENTRE = BOX / 2
MANTLE = OutlinePath(
    [(31, 70), (17, 42), (33, 6), (60, 6), (87, 6), (103, 42), (89, 70), (77, 75), (43, 75), (31, 70), (31, 70)],
    [
        OutlinePath.MOVETO,
        *[OutlinePath.CURVE4] * 8,
        OutlinePath.CURVE4,
        OutlinePath.CLOSEPOLY,
    ],
)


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


def arm_outline(start: tuple[float, float], end: tuple[float, float], width: float) -> np.ndarray:
    """A tapered arm from the body to a card.

    Args:
        start: Where the arm leaves the body.
        end: Where it meets the card.
        width: Width at the body; the arm narrows to 55 % of it.

    Returns:
        The outline of the arm.
    """
    (start_x, start_y), (end_x, end_y) = start, end
    drop = end_y - start_y
    centre_line = bezier(
        [(start_x, start_y), (start_x, start_y + 0.55 * drop), (end_x, start_y + 0.45 * drop), (end_x, end_y)]
    )
    return tapered(centre_line, width, width * 0.55)


def arm_patch(start: tuple[float, float], end: tuple[float, float], width: float, colour: str) -> Polygon:
    """A filled arm, ready to add to an axes.

    Args:
        start: Where the arm leaves the body.
        end: Where it meets the card.
        width: Width at the body.
        colour: Fill colour.

    Returns:
        The polygon.
    """
    return Polygon(arm_outline(start, end, width), closed=True, fc=colour, ec="none", zorder=2)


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


def draw_card(
    axes: Axes,
    centre: tuple[float, float],
    size: float,
    kind: str,
    colours: dict[str, str],
    thickness: float,
    edge: str = "none",
) -> None:
    """A rounded card holding one pictogram.

    Args:
        axes: The axes to draw on.
        centre: Centre of the card.
        size: Side length of the card.
        kind: ``"bars"``, ``"table"``, ``"diagram"`` or ``"line"``.
        colours: Colours by name: ``tile``, ``ink`` and ``highlight``.
        thickness: Stroke width of the pictogram, in drawing units.
        edge: Outline colour of the card, ``"none"`` for no outline.
    """
    cx, cy = centre
    half = size / 2
    unit = points_per_unit(axes)
    edge_width = 0.65 * unit if edge != "none" else 0.0
    axes.add_patch(
        FancyBboxPatch(
            (cx - half, cy - half),
            size,
            size,
            boxstyle=f"round,pad=0,rounding_size={size * 0.18}",
            fc=colours["tile"],
            ec=edge,
            lw=edge_width,
            zorder=4,
        )
    )
    inner = size * 0.64
    left, top = cx - inner / 2, cy - inner / 2
    ink, stroke = colours["ink"], thickness * unit * 0.85
    if kind == "bars":
        width = inner / 4.2
        for index, height in enumerate((0.45, 0.8, 0.6)):
            axes.add_patch(
                Rectangle(
                    (left + index * width * 1.6, top + inner * (1 - height)),
                    width,
                    inner * height,
                    fc=ink,
                    ec="none",
                    zorder=5,
                )
            )
    elif kind == "table":
        axes.add_patch(Rectangle((left, top), inner, inner * 0.28, fc=ink, ec="none", zorder=5))
        for fraction in (0.62, 0.9):
            axes.plot(
                [left, left + inner],
                [top + inner * fraction] * 2,
                color=ink,
                lw=stroke,
                solid_capstyle="butt",
                zorder=5,
            )
        axes.plot([cx, cx], [top + inner * 0.28, top + inner], color=ink, lw=stroke, zorder=5)
    elif kind == "diagram":
        nodes = [
            (cx, top + inner * 0.12),
            (left + inner * 0.1, top + inner * 0.88),
            (left + inner * 0.9, top + inner * 0.88),
        ]
        for target in (1, 2):
            axes.plot(
                [nodes[0][0], nodes[target][0]],
                [nodes[0][1], nodes[target][1]],
                color=ink,
                lw=stroke,
                solid_capstyle="round",
                zorder=5,
            )
        for node in nodes:
            axes.add_patch(Circle(node, inner * 0.17, fc=ink, ec="none", zorder=6))
    else:
        points = [
            (left, top + inner * 0.82),
            (left + inner * 0.38, top + inner * 0.5),
            (left + inner * 0.62, top + inner * 0.62),
            (left + inner, top + inner * 0.12),
        ]
        axes.plot(
            *np.array(points).T,
            color=ink,
            lw=thickness * unit,
            solid_capstyle="round",
            solid_joinstyle="round",
            zorder=5,
        )
        axes.add_patch(Circle(points[-1], inner * 0.2, fc=colours["highlight"], ec="none", zorder=6))
