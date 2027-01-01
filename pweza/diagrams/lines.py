"""Lines of a diagram that are not block arrows: curved arrows, dimension brackets, leader lines and plain lines."""

from matplotlib.axes import Axes
from matplotlib.patches import FancyArrowPatch

from pweza.diagrams.shapes import role_colour
from pweza.style import Style

LINE_WIDTH = 0.8
LEADER_WIDTH = 0.6
ARROW_HEAD = 7
BRACKET_HEAD = 5
DASH_PATTERN = (0, (3, 2))
CURVED_SHRINK = 4  # points left between a curved arrow and the shapes it joins


def line_colour(style: Style, role: str | None) -> str:
    """The colour of a line: muted grey by default, or the colour of a diagram role.

    Args:
        style: The style whose palette to read.
        role: ``None`` for muted grey, or ``"subject"``, ``"highlight"``, ``"support"`` or ``"grey"``.

    Returns:
        The colour.

    Raises:
        ValueError: If ``role`` is not a diagram role.

    Examples:
        >>> from pweza.style import STANDARD_STYLE
        >>> line_colour(STANDARD_STYLE, None) == STANDARD_STYLE.palette.grey_dark
        True
    """
    return style.palette.grey_dark if role is None else role_colour(style, role)


def draw_curved_arrow(
    axes: Axes,
    style: Style,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    bend: float = 0.15,
    role: str | None = None,
) -> None:
    """A single curved arrow with its head at ``end``, for a flow that must go around other shapes.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        start: Where the arrow leaves, in axes units.
        end: Where the head points, in axes units.
        bend: Curvature as a share of the distance; positive bends to the left of the direction of travel.
        role: Colour role; muted grey by default.
    """
    axes.add_patch(
        FancyArrowPatch(
            start,
            end,
            connectionstyle=f"arc3,rad={bend}",
            arrowstyle="-|>",
            mutation_scale=ARROW_HEAD,
            color=line_colour(style, role),
            linewidth=LINE_WIDTH,
            shrinkA=CURVED_SHRINK,
            shrinkB=CURVED_SHRINK,
            zorder=1,
        )
    )


def draw_bracket(
    axes: Axes, style: Style, start: tuple[float, float], end: tuple[float, float], *, role: str | None = None
) -> None:
    """A dimension line with a head at both ends, to show the extent of something.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        start: One end, in axes units.
        end: The other end, in axes units.
        role: Colour role; muted grey by default.
    """
    axes.annotate(
        "",
        end,
        start,
        arrowprops={
            "arrowstyle": "<|-|>",
            "color": line_colour(style, role),
            "linewidth": LINE_WIDTH,
            "mutation_scale": BRACKET_HEAD,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )


def draw_leader(axes: Axes, style: Style, anchor: tuple[float, float], target: tuple[float, float]) -> None:
    """A thin line from a label to the mark it names.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        anchor: The end at the label, in axes units.
        target: The end at the mark, in axes units.
    """
    axes.plot(
        [anchor[0], target[0]],
        [anchor[1], target[1]],
        color=style.palette.grey_dark,
        linewidth=LEADER_WIDTH,
        zorder=5,
    )


def draw_line(
    axes: Axes,
    style: Style,
    start: tuple[float, float],
    end: tuple[float, float],
    *,
    dashed: bool = False,
    role: str | None = None,
    width: float = LEADER_WIDTH,
) -> None:
    """A plain line, solid or dashed, with round ends.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        start: One end, in axes units.
        end: The other end, in axes units.
        dashed: Whether to draw it dashed, as for a boundary or a threshold.
        role: Colour role; muted grey by default.
        width: Line width in points.
    """
    axes.plot(
        [start[0], end[0]],
        [start[1], end[1]],
        color=line_colour(style, role),
        linewidth=width,
        linestyle=DASH_PATTERN if dashed else "solid",
        solid_capstyle="round",
        zorder=2,
    )
