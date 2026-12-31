"""Small framed shapes of a diagram: icon badges, plain cards and pills."""

from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyBboxPatch

from pweza.diagrams.icons import draw_icon
from pweza.diagrams.shapes import FILL_TINT, ROUNDING, role_colour
from pweza.engines.pyplot import installed_families
from pweza.style import Style

BADGE_RADIUS = 0.17  # inches
BADGE_ICON_SCALE = 1.5  # icon size as a multiple of the style's base size
BADGE_LINE_WIDTH = 1.2
CARD_LINE_WIDTH = 0.6
PILL_LINE_WIDTH = 1.0
PILL_ROUNDING = 0.5  # share of the pill's height


def draw_badge(
    axes: Axes,
    style: Style,
    centre: tuple[float, float],
    icon: str,
    *,
    role: str = "subject",
    filled: bool = True,
    radius: float | None = None,
    scale: float = 1.0,
) -> None:
    """A Bootstrap icon in a round badge: a solid disc with a white icon, or a white disc with a coloured ring.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        centre: Centre of the badge, in axes units.
        icon: Name of a Bootstrap icon.
        role: Colour role of the disc or ring.
        filled: Whether the disc is solid.
        radius: Radius in axes units; 0.17 inch by default.
        scale: Axes units in one inch.

    Raises:
        KeyError: If ``icon`` is not a Bootstrap icon name.
    """
    colour = role_colour(style, role)
    background = style.palette.background
    size = BADGE_RADIUS * scale if radius is None else radius
    axes.add_patch(
        Circle(
            centre,
            size,
            facecolor=colour if filled else background,
            edgecolor=colour,
            linewidth=BADGE_LINE_WIDTH,
            zorder=5,
        )
    )
    draw_icon(
        axes,
        centre,
        icon,
        style.base_size * BADGE_ICON_SCALE * size / (BADGE_RADIUS * scale),
        background if filled else colour,
        zorder=6,
    )


def draw_card(
    axes: Axes, style: Style, box: tuple[float, float, float, float], *, role: str | None = None, scale: float = 1.0
) -> FancyBboxPatch:
    """A rounded panel behind other shapes: white with a hairline edge, or a pale tint of a role without an edge.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        box: Left, bottom, width and height, in axes units.
        role: Colour role of the tint; ``None`` for a white card with a hairline edge.
        scale: Axes units in one inch.

    Returns:
        The card's patch.
    """
    palette = style.palette
    patch = FancyBboxPatch(
        (box[0], box[1]),
        box[2],
        box[3],
        boxstyle=f"round,pad=0,rounding_size={ROUNDING * scale}",
        facecolor=palette.background if role is None else palette.role_tint(role, FILL_TINT),
        edgecolor=palette.rule if role is None else "none",
        linewidth=CARD_LINE_WIDTH,
        zorder=1,
    )
    axes.add_patch(patch)
    return patch


def draw_pill(
    axes: Axes,
    style: Style,
    box: tuple[float, float, float, float],
    text: str,
    *,
    role: str = "subject",
    scale: float = 1.0,
) -> FancyBboxPatch:
    """A fully rounded outline with a short centred label, for a result readout or a tag.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        box: Left, bottom, width and height, in axes units.
        text: The label; it is not wrapped, so keep it short.
        role: Colour role of the outline.
        scale: Axes units in one inch.

    Returns:
        The pill's patch.
    """
    left, bottom, width, height = box
    patch = FancyBboxPatch(
        (left, bottom),
        width,
        height,
        boxstyle=f"round,pad=0,rounding_size={PILL_ROUNDING * height}",
        facecolor=style.palette.background,
        edgecolor=role_colour(style, role),
        linewidth=PILL_LINE_WIDTH,
        zorder=2,
    )
    axes.add_patch(patch)
    axes.text(
        left + width / 2,
        bottom + height / 2,
        text,
        fontsize=style.base_size - 2,
        fontfamily=installed_families(style),
        color=style.palette.ink,
        ha="center",
        va="center",
        zorder=3,
    )
    return patch
