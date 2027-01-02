"""Solid shapes of a diagram: ellipses, rounded bars and wedges of a ring, filled in a colour role."""

from matplotlib.axes import Axes
from matplotlib.colors import to_rgba
from matplotlib.patches import Ellipse, FancyBboxPatch, Patch, Wedge

from pweza.diagrams.components import Shape
from pweza.diagrams.shapes import FILL_TINT, role_colour, role_tint
from pweza.style import Style

SHAPE_KINDS = ("ellipse", "bar", "wedge")
OUTLINE_WIDTH = 0.8
BAR_ROUNDING = 0.5  # share of a bar's height
LAYERS = {"ellipse": 1.0, "bar": 2.0, "wedge": 1.5}  # drawing order; lines are at 2
RAISED_LAYER = 2.5


def draw_shape(axes: Axes, style: Style, shape: Shape) -> Patch:
    """Draw an ellipse, a rounded bar or a wedge in the colour of its role.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        shape: What to draw; its sizes are in axes units, so scale a layout first with ``Layout.scaled``.

    Returns:
        The shape's patch.

    Raises:
        ValueError: If the kind is unknown, or the role is not a diagram role.

    Examples:
        >>> import matplotlib.pyplot as plt
        >>> from pweza.style import OCEAN_STYLE
        >>> figure, axes = plt.subplots()
        >>> type(draw_shape(axes, OCEAN_STYLE, Shape("ellipse", (0.0, 0.0, 1.0, 2.0)))).__name__
        'Ellipse'
        >>> plt.close(figure)
    """
    if shape.kind not in SHAPE_KINDS:
        raise ValueError(f"unknown shape kind {shape.kind!r}; choose one of {', '.join(SHAPE_KINDS)}")
    colour = role_colour(style, shape.role)
    fill = colour if shape.tint == 0 else role_tint(style, shape.role, FILL_TINT if shape.tint is None else shape.tint)
    if shape.opacity < 1.0:
        fill = to_rgba(fill, shape.opacity)
    edge = colour if shape.outline else "none"
    left, bottom, width, height = shape.box
    zorder = RAISED_LAYER if shape.raised else LAYERS[shape.kind]
    if shape.kind == "ellipse":
        patch: Patch = Ellipse(
            (left + width / 2, bottom + height / 2),
            width,
            height,
            facecolor=fill,
            edgecolor=edge,
            linewidth=OUTLINE_WIDTH,
            zorder=zorder,
        )
    elif shape.kind == "bar":
        patch = FancyBboxPatch(
            (left, bottom),
            width,
            height,
            boxstyle=f"round,pad=0,rounding_size={min(width, height) * BAR_ROUNDING}",
            facecolor=fill,
            edgecolor=edge,
            linewidth=OUTLINE_WIDTH,
            zorder=zorder,
        )
    else:
        patch = Wedge(
            (left + width / 2, bottom + height / 2),
            width / 2,
            shape.start,
            shape.end,
            width=shape.thickness or None,
            facecolor=fill,
            edgecolor=edge,
            linewidth=OUTLINE_WIDTH,
            zorder=zorder,
        )
    axes.add_patch(patch)
    return patch
