"""Flat pictograms of things that stand on the ground: crates, a factory, a warehouse, a shop, a house and more.

Each is drawn from a few rectangles and polygons in the ink of the style, a white wall, a pale window and a grey
door, so that a scene of several reads as one drawing. A pictogram is placed by the middle of its bottom edge and a
height, and it is drawn in axes units, so it scales with the diagram.
"""

from collections.abc import Callable

from matplotlib.axes import Axes
from matplotlib.patches import Circle, Polygon, Rectangle

from pweza.choices import PICTOGRAM_NAMES
from pweza.diagrams.icons import draw_icon
from pweza.diagrams.shapes import role_tint
from pweza.style import Style

OUTLINE_WIDTH = 0.8  # points
WINDOW_TINT = 0.55  # share of white in a window
WALL_LAYER = 3
TRIM_LAYER = 4
POINTS_PER_INCH = 72.0


class Brush:
    """Draws shapes in unit coordinates: x across from the middle of the base, y up, both in multiples of the height."""

    def __init__(self, axes: Axes, style: Style, base: tuple[float, float], height: float, role: str) -> None:
        """Set where and how large the pictogram is, and the colours it uses.

        Args:
            axes: The axes to draw on.
            style: The style whose palette gives the colours.
            base: The middle of the bottom edge, in axes units.
            height: The height of the pictogram, in axes units.
            role: The colour role of the windows.
        """
        self.axes = axes
        self.base = base
        self.height = height
        palette = style.palette
        self.ink = palette.ink
        self.wall = palette.background
        self.door = palette.grey
        self.window = role_tint(style, role, WINDOW_TINT)
        self.accent = palette.subject

    def point(self, across: float, up: float) -> tuple[float, float]:
        """A point in unit coordinates as a point of the axes.

        Args:
            across: Distance across from the middle, in heights.
            up: Distance above the base, in heights.

        Returns:
            The point in axes units.
        """
        return (self.base[0] + across * self.height, self.base[1] + up * self.height)

    def box(
        self, left: float, bottom: float, right: float, top: float, fill: str, *, edge: str | None, layer: int
    ) -> None:
        """Draw a rectangle given by its corners in unit coordinates.

        Args:
            left: Left edge.
            bottom: Bottom edge.
            right: Right edge.
            top: Top edge.
            fill: Fill colour.
            edge: Edge colour, or ``None`` for no edge.
            layer: Drawing order.
        """
        corner = self.point(left, bottom)
        self.axes.add_patch(
            Rectangle(
                corner,
                (right - left) * self.height,
                (top - bottom) * self.height,
                facecolor=fill,
                edgecolor=edge or "none",
                linewidth=OUTLINE_WIDTH if edge else 0.0,
                zorder=layer,
            )
        )

    def polygon(self, corners: list[tuple[float, float]], fill: str, *, layer: int = TRIM_LAYER) -> None:
        """Draw a filled polygon given by its corners in unit coordinates.

        Args:
            corners: The corners, in order.
            fill: Fill colour; the edge takes the same colour.
            layer: Drawing order.
        """
        self.axes.add_patch(
            Polygon(
                [self.point(*corner) for corner in corners],
                closed=True,
                facecolor=fill,
                edgecolor=fill,
                linewidth=OUTLINE_WIDTH,
                joinstyle="round",
                zorder=layer,
            )
        )

    def line(self, start: tuple[float, float], end: tuple[float, float], colour: str, width: float) -> None:
        """Draw a straight line between two points in unit coordinates.

        Args:
            start: First end.
            end: Second end.
            colour: Line colour.
            width: Line width, points.
        """
        first, second = self.point(*start), self.point(*end)
        self.axes.plot(
            [first[0], second[0]], [first[1], second[1]], color=colour, linewidth=width, zorder=TRIM_LAYER + 1
        )


def crates(brush: Brush) -> None:
    """Three crates stacked on the ground, each with a slat.

    Args:
        brush: Where and how to draw.
    """
    for across, up in ((-0.27, 0.0), (0.27, 0.0), (0.0, 0.48)):
        brush.box(across - 0.25, up, across + 0.25, up + 0.48, brush.wall, edge=brush.ink, layer=WALL_LAYER)
        brush.line((across - 0.25, up + 0.24), (across + 0.25, up + 0.24), brush.door, 0.5)


def factory(brush: Brush) -> None:
    """A hall with a sawtooth roof, a chimney, a door and two windows.

    Args:
        brush: Where and how to draw.
    """
    brush.box(0.27, 0.42, 0.44, 1.0, brush.ink, edge=None, layer=2)
    brush.box(-0.5, 0.0, 0.5, 0.42, brush.wall, edge=brush.ink, layer=WALL_LAYER)
    teeth = [(-0.5, 0.42), (-0.5, 0.72), (-0.1, 0.42), (-0.1, 0.72), (0.3, 0.42), (0.3, 0.72), (0.5, 0.42)]
    brush.polygon(teeth, brush.ink)
    brush.box(-0.08, 0.0, 0.14, 0.22, brush.door, edge=None, layer=TRIM_LAYER)
    for across in (-0.36, 0.2):
        brush.box(across, 0.14, across + 0.16, 0.3, brush.window, edge=None, layer=TRIM_LAYER)


def warehouse(brush: Brush) -> None:
    """A low wide building with a flat roof and two roll doors.

    Args:
        brush: Where and how to draw.
    """
    brush.box(-0.62, 0.0, 0.62, 0.5, brush.wall, edge=brush.ink, layer=WALL_LAYER)
    brush.box(-0.66, 0.5, 0.66, 0.63, brush.ink, edge=None, layer=TRIM_LAYER)
    for across in (-0.44, 0.1):
        brush.box(across, 0.0, across + 0.34, 0.38, brush.door, edge=None, layer=TRIM_LAYER)
        brush.line((across, 0.2), (across + 0.34, 0.2), brush.wall, 0.4)


def shop(brush: Brush) -> None:
    """A shop front with a striped awning, a window and a door.

    Args:
        brush: Where and how to draw.
    """
    brush.box(-0.5, 0.0, 0.5, 0.56, brush.wall, edge=brush.ink, layer=WALL_LAYER)
    stripe = 1.08 / 5
    for number in range(5):
        colour = brush.ink if number % 2 == 0 else brush.door
        brush.box(
            -0.54 + stripe * number, 0.4, -0.54 + stripe * (number + 1), 0.6, colour, edge=None, layer=TRIM_LAYER + 1
        )
    brush.box(-0.38, 0.08, -0.04, 0.3, brush.window, edge=None, layer=TRIM_LAYER)
    brush.box(0.14, 0.0, 0.34, 0.3, brush.door, edge=None, layer=TRIM_LAYER)


def house(brush: Brush) -> None:
    """A house with a pitched roof, a window and a door.

    Args:
        brush: Where and how to draw.
    """
    brush.box(-0.3, 0.0, 0.3, 0.55, brush.wall, edge=brush.ink, layer=WALL_LAYER)
    brush.polygon([(-0.38, 0.55), (0.0, 0.95), (0.38, 0.55)], brush.ink)
    brush.box(-0.2, 0.24, -0.06, 0.4, brush.window, edge=None, layer=TRIM_LAYER)
    brush.box(0.08, 0.0, 0.22, 0.32, brush.door, edge=None, layer=TRIM_LAYER)


def solar_house(brush: Brush) -> None:
    """A house with a module of solar panels on each slope of its roof.

    Args:
        brush: Where and how to draw.
    """
    house(brush)
    slope = 0.4 / 0.38
    for side in (-1.0, 1.0):
        near, far = 0.08, 0.3
        quad = [
            (side * near, 0.95 - slope * near + 0.02),
            (side * far, 0.95 - slope * far + 0.02),
            (side * far, 0.95 - slope * far + 0.09),
            (side * near, 0.95 - slope * near + 0.09),
        ]
        brush.polygon(quad, brush.accent, layer=TRIM_LAYER + 2)


def transformer(brush: Brush) -> None:
    """A pole that carries the symbol of a transformer, two coupled windings, at its top.

    Args:
        brush: Where and how to draw.
    """
    brush.line((0.0, 0.0), (0.0, 0.78), brush.door, 2.0)
    centre = brush.point(0.0, 0.88)
    brush.axes.add_patch(Circle(centre, 0.19 * brush.height, facecolor=brush.wall, edgecolor="none", zorder=WALL_LAYER))
    for shift in (0.07, -0.07):
        brush.axes.add_patch(
            Circle(
                (centre[0], centre[1] + shift * brush.height),
                0.11 * brush.height,
                facecolor="none",
                edgecolor=brush.ink,
                linewidth=1.1,
                zorder=TRIM_LAYER,
            )
        )


def people(brush: Brush) -> None:
    """Three people standing side by side.

    Args:
        brush: Where and how to draw.
    """
    size = 0.5 * brush.height * POINTS_PER_INCH / _axes_per_inch(brush)
    for across in (-0.3, 0.0, 0.3):
        draw_icon(brush.axes, brush.point(across, 0.32), "person-fill", size, brush.ink, zorder=TRIM_LAYER)


def car(brush: Brush) -> None:
    """A car seen from the front.

    Args:
        brush: Where and how to draw.
    """
    size = 1.1 * brush.height * POINTS_PER_INCH / _axes_per_inch(brush)
    draw_icon(brush.axes, brush.point(0.0, 0.5), "car-front-fill", size, brush.accent, zorder=TRIM_LAYER)


def _axes_per_inch(brush: Brush) -> float:
    """The number of axes units in one inch along the horizontal, to turn a height into points.

    Args:
        brush: Where and how to draw.

    Returns:
        Axes units per inch.
    """
    axes = brush.axes
    width_inches = axes.get_window_extent().width / axes.figure.dpi
    low, high = axes.get_xlim()
    return (high - low) / width_inches


PICTOGRAMS: dict[str, Callable[[Brush], None]] = {
    "crates": crates,
    "factory": factory,
    "warehouse": warehouse,
    "shop": shop,
    "house": house,
    "solar-house": solar_house,
    "transformer": transformer,
    "people": people,
    "car": car,
}


def draw_pictogram(
    axes: Axes, style: Style, base: tuple[float, float], name: str, height: float, *, role: str = "support"
) -> None:
    """Draw a pictogram standing on the ground at a point.

    Args:
        axes: The axes to draw on.
        style: The style whose palette gives the colours.
        base: The middle of the bottom edge, in axes units.
        name: One of ``PICTOGRAM_NAMES``.
        height: The height of the drawing, in axes units.
        role: The colour role of the windows.

    Raises:
        ValueError: If ``name`` is not a pictogram.
    """
    if name not in PICTOGRAMS:
        raise ValueError(f"unknown pictogram {name!r}; choose one of {', '.join(PICTOGRAM_NAMES)}")
    PICTOGRAMS[name](Brush(axes, style, base, height, role))
