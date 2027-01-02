"""Drawing a whole layout: every kind of shape in its order, on any axes."""

from matplotlib.axes import Axes

from pweza.diagrams.badges import draw_badge, draw_card, draw_group
from pweza.diagrams.captions import draw_label, tone_colour
from pweza.diagrams.components import Layout
from pweza.diagrams.icons import draw_icon
from pweza.diagrams.lines import draw_line
from pweza.diagrams.pictograms import draw_pictogram
from pweza.diagrams.shapes import draw_arrow, draw_block, draw_header
from pweza.diagrams.solids import draw_shape
from pweza.style import Style

HEADER_INSET = 0.05  # inches from the left edge to the title
HEADER_RISE = 0.2  # inches from the top of a diagram down to its title's baseline


def draw_layout(axes: Axes, style: Style, layout: Layout, *, scale: float = 1.0) -> None:
    """Draw a layout's cards, groups, rules, blocks, arrows, badges, labels and heading onto any axes.

    This is the one entry point other libraries need: compute a layout (or build your own ``Layout``), then draw it
    on an axes you own, in your own style. Regions are left empty for the caller to draw into.

    Args:
        axes: The axes to draw on.
        style: The style to draw.
        layout: The shapes to draw, already in the axes' units (see ``Layout.scaled``).
        scale: Axes units in one inch.
    """
    for card in layout.cards:
        draw_card(axes, style, card.box, role=card.role, scale=scale)
    for shape in layout.shapes:
        draw_shape(axes, style, shape)
    for group in layout.groups:
        draw_group(axes, style, group.box, group.name, scale=scale)
    for rule in layout.rules:
        draw_line(axes, style, rule.start, rule.end, dashed=rule.dashed, role=rule.role, width=rule.width)
    for item in layout.blocks:
        draw_block(axes, style, item.box, item.text, role=item.role, icon=item.icon, scale=scale)
    for item in layout.pictograms:
        draw_pictogram(axes, style, item.base, item.name, item.height, role=item.role)
    for link in layout.links:
        draw_arrow(axes, style, link.points, label=link.label, scale=scale, role=link.role)
    for badge in layout.badges:
        draw_badge(axes, style, badge.centre, badge.icon, role=badge.role, filled=badge.filled, scale=scale)
    for glyph in layout.glyphs:
        draw_icon(axes, glyph.centre, glyph.icon, glyph.size, tone_colour(style, glyph.tone), zorder=5)
    for label in layout.labels:
        draw_label(
            axes,
            style,
            label.position,
            label.text,
            tone=label.tone,
            size=label.size,
            bold=label.bold,
            align=label.align,
            valign=label.valign,
        )
    if layout.title:
        left, bottom = layout.origin
        position = (left + HEADER_INSET * scale, bottom + layout.height - HEADER_RISE * scale)
        draw_header(axes, style, position, layout.title, layout.subtitle, scale=scale)
