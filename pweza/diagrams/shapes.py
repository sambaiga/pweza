"""Drawing primitives of a block diagram: pale blocks with one accent bar, thin straight arrows and number chips.

Every shape is drawn on an axes that spans the figure, so a label of 8 pt is 8 pt on the page. Sizes are written in
inches; ``scale`` is the number of axes units in one inch (1 for an inch axes, 25.4 for a millimetre axes), by which
every fixed size is multiplied. Colours come from the style's palette by role.
"""

from collections.abc import Sequence
from itertools import pairwise

from matplotlib.axes import Axes
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from pweza.diagrams.icons import draw_icon
from pweza.diagrams.layout import wrap_text
from pweza.engines.pyplot import heading_families, installed_families
from pweza.style import Style
from pweza.typefaces import EMPHASIS_WEIGHT

ROLES = ("subject", "highlight", "support", "muted", "grey")
PALETTE_FIELDS = {"muted": "grey_dark"}  # roles whose palette field has another name
FILL_TINT = 0.88  # share of white in a block's fill, so areas stay pale
EDGE_TINT = 0.45  # share of white in a block's edge
ACCENT_WIDTH = 0.05
ACCENT_INSET = 0.06  # space above and below the accent bar, inches
ROUNDING = 0.05
LABEL_OFFSET = 0.06  # distance of an arrow's label from the line, inches
SIDE_LABEL_OFFSET = 0.08
CHIP_RADIUS = 0.09
SUBTITLE_DROP = 0.17  # distance from a title's baseline to its subtitle, inches
ARROW_WEIGHT = 0.8  # line width of an arrow, points
ARROW_HEAD = 7
ICON_COLUMN = 0.38  # width kept free on the left of a wide block for its icon, inches
ICON_STRIP = 0.45  # height kept free at the top of a narrow block for its icon, inches
ICON_SCALE = 2.0  # icon size as a multiple of the label's font size
WIDE_BLOCK = 2.5  # a block this many times wider than tall carries its icon at the left, otherwise above


def role_colour(style: Style, role: str) -> str:
    """The colour of a role of a diagram: ``subject``, ``highlight``, ``support``, ``muted`` or ``grey``.

    Args:
        style: The style whose palette to read.
        role: The role.

    Returns:
        The colour.

    Raises:
        ValueError: If ``role`` is not a diagram role.

    Examples:
        >>> from pweza.style import OCEAN_STYLE
        >>> role_colour(OCEAN_STYLE, "highlight")
        '#E26029'
    """
    if role not in ROLES:
        raise ValueError(f"unknown diagram role {role!r}; choose one of {', '.join(ROLES)}")
    return getattr(style.palette, PALETTE_FIELDS.get(role, role))


def role_tint(style: Style, role: str, amount: float) -> str:
    """A diagram role's colour mixed towards white, for fills under marks.

    Args:
        style: The style whose palette to read.
        role: A diagram role.
        amount: Share of white, from 0 to 1.

    Returns:
        The tinted colour.

    Raises:
        ValueError: If ``role`` is not a diagram role.

    Examples:
        >>> from pweza.style import OCEAN_STYLE
        >>> role_tint(OCEAN_STYLE, "muted", 1.0)
        '#FFFFFF'
    """
    if role not in ROLES:
        raise ValueError(f"unknown diagram role {role!r}; choose one of {', '.join(ROLES)}")
    return style.palette.role_tint(PALETTE_FIELDS.get(role, role), amount)


def draw_block(
    axes: Axes,
    style: Style,
    box: tuple[float, float, float, float],
    text: str,
    *,
    role: str = "subject",
    fontsize: float | None = None,
    icon: str | None = None,
    scale: float = 1.0,
) -> FancyBboxPatch:
    """A pale rounded block with a thin edge, one accent bar on the left and its text centred.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        box: Left, bottom, width and height, in axes units.
        text: The label; it is wrapped to fit the width.
        role: Colour role of the block.
        fontsize: Font size in points; the style's base size less two by default.
        icon: Name of a Bootstrap icon drawn in the role colour, above the label of a narrow block and at the left
            of a wide one.
        scale: Axes units in one inch.

    Returns:
        The block's patch.

    Raises:
        KeyError: If ``icon`` is not a Bootstrap icon name.
    """
    left, bottom, width, height = box
    size = fontsize or style.base_size - 2
    colour = role_colour(style, role)
    palette = style.palette
    patch = FancyBboxPatch(
        (left, bottom),
        width,
        height,
        boxstyle=f"round,pad=0,rounding_size={ROUNDING * scale}",
        linewidth=0.7,
        edgecolor=role_tint(style, role, EDGE_TINT),
        facecolor=role_tint(style, role, FILL_TINT),
        zorder=2,
    )
    axes.add_patch(patch)
    inset = ACCENT_INSET * scale
    accent = ACCENT_WIDTH * scale
    axes.add_patch(
        Rectangle((left, bottom + inset), accent, height - 2 * inset, facecolor=colour, edgecolor="none", zorder=3)
    )
    beside = bool(icon) and width >= WIDE_BLOCK * height
    above = bool(icon) and not beside
    reserved = ICON_COLUMN * scale if beside else 0.0
    strip = ICON_STRIP * scale if above else 0.0
    if icon:
        centre = (
            (left + accent + reserved / 2, bottom + height / 2)
            if beside
            else (left + width / 2 + accent / 2, bottom + height - strip / 2 - 0.05 * scale)
        )
        draw_icon(axes, centre, icon, size * ICON_SCALE, colour)
    axes.text(
        left + reserved + (width - reserved) / 2 + accent / 2,
        bottom + (height - strip) / 2,
        wrap_text(text, (width - reserved) / scale, size),
        fontsize=size,
        fontfamily=installed_families(style),
        color=palette.ink,
        ha="center",
        va="center",
        linespacing=1.15,
        zorder=3,
    )
    return patch


def draw_arrow(
    axes: Axes,
    style: Style,
    points: Sequence[tuple[float, float]],
    *,
    label: str | None = None,
    fontsize: float | None = None,
    scale: float = 1.0,
    role: str | None = None,
    weight: float = ARROW_WEIGHT,
) -> None:
    """An arrow through the points with straight segments and its head on the last one.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        points: Two or more ``(x, y)`` points; consecutive points differ in one coordinate only.
        label: Text above the first segment, in muted text.
        fontsize: Font size of the label; the style's base size less three by default.
        scale: Axes units in one inch.
        role: Colour role of the arrow; muted grey by default.
        weight: Line width in points; the head grows with it, so a heavy arrow shows a large quantity.

    Raises:
        ValueError: If fewer than two points are given, a segment is neither horizontal nor vertical, or
            ``weight`` is not positive.
    """
    if len(points) < 2:
        raise ValueError("an arrow needs at least two points")
    if weight <= 0:
        raise ValueError(f"an arrow needs a positive weight, got {weight}")
    for (x0, y0), (x1, y1) in pairwise(points):
        if x0 != x1 and y0 != y1:
            raise ValueError(f"the segment {(x0, y0)} to {(x1, y1)} is neither horizontal nor vertical")
    colour = style.palette.grey_dark if role is None else role_colour(style, role)
    for start, end in pairwise(points[:-1]):
        axes.plot([start[0], end[0]], [start[1], end[1]], color=colour, lw=weight, zorder=1, solid_capstyle="butt")
    axes.add_patch(
        FancyArrowPatch(
            points[-2],
            points[-1],
            arrowstyle="-|>",
            mutation_scale=ARROW_HEAD * max(1.0, weight / ARROW_WEIGHT) ** 0.5,
            color=colour,
            linewidth=weight,
            zorder=1,
            shrinkA=0,
            shrinkB=0,
        )
    )
    if label:
        (x0, y0), (x1, y1) = points[0], points[1]
        vertical = x0 == x1
        axes.text(
            x0 + SIDE_LABEL_OFFSET * scale if vertical else (x0 + x1) / 2,
            (y0 + y1) / 2 if vertical else y0 + LABEL_OFFSET * scale,
            label,
            fontsize=fontsize or style.base_size - 3,
            fontfamily=installed_families(style),
            color=colour,
            ha="left" if vertical else "center",
            va="center" if vertical else "bottom",
            zorder=3,
        )


def draw_chip(
    axes: Axes,
    style: Style,
    centre: tuple[float, float],
    number: int,
    *,
    radius: float | None = None,
    scale: float = 1.0,
) -> None:
    """A small solid disc in the highlight colour with a white number, which ties a mark to a key.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        centre: Centre of the disc, in axes units.
        number: The number in the disc.
        radius: Radius in axes units; 0.09 inch by default.
        scale: Axes units in one inch.
    """
    palette = style.palette
    size = CHIP_RADIUS * scale if radius is None else radius
    axes.add_patch(
        Circle(centre, size, facecolor=palette.highlight, edgecolor=palette.background, linewidth=0.8, zorder=5)
    )
    axes.text(
        centre[0],
        centre[1] - 0.003 * scale,
        str(number),
        fontsize=style.base_size - 3,
        fontfamily=installed_families(style),
        fontweight=EMPHASIS_WEIGHT,
        color=palette.background,
        ha="center",
        va="center",
        zorder=6,
    )


def draw_header(
    axes: Axes,
    style: Style,
    position: tuple[float, float],
    title: str,
    subtitle: str = "",
    tag: str = "",
    scale: float = 1.0,
) -> None:
    """A bold title, with an optional panel tag such as ``(a)`` before it and a grey subtitle line under it.

    Args:
        axes: The canvas axes.
        style: The style to draw.
        position: Left edge and baseline of the title, in axes units.
        title: The title, in sentence case.
        subtitle: One line saying what the diagram shows.
        tag: A panel tag, such as ``"(a)"``.
        scale: Axes units in one inch.
    """
    palette = style.palette
    families = installed_families(style)
    left, baseline = position
    axes.text(
        left,
        baseline,
        f"{tag} {title}".strip(),
        fontsize=style.base_size,
        fontfamily=heading_families(style),
        fontweight=EMPHASIS_WEIGHT,
        color=palette.ink,
        ha="left",
        va="baseline",
    )
    if subtitle:
        axes.text(
            left,
            baseline - SUBTITLE_DROP * scale,
            subtitle,
            fontsize=style.base_size - 2,
            fontfamily=families,
            color=palette.grey_dark,
            ha="left",
            va="baseline",
        )
