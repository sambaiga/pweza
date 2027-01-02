"""Layout of a chain of stations: one flow moves from left to right and another, each with a quantity, moves back.

A pure function that returns a ``Layout`` of inch positions; nothing here draws.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pweza.choices import PICTOGRAM_NAMES
from pweza.diagrams.arrange import MARGIN, TITLE_SPACE
from pweza.diagrams.components import Badge, Glyph, Label, Layout, Link, Pictogram, Rule, Shape
from pweza.diagrams.layout import check_words_fit, wrap_text
from pweza.diagrams.procedures import CAPTION_LINE, CAPTION_POINTS, TITLE_POINTS

MINIMUM_STATIONS = 2
MAXIMUM_STATIONS = 6
BADGE_RADIUS = 0.17
NAME_ROW = 0.3  # height of the row of station names
GROUND_ROW = 0.2  # height of the ground line above the names
GOODS_ROW = 0.42  # height of the icons and goods arrows above the ground line
ORDERS_ROW = 1.5  # height of the centre of the order arrows above the names
HEADING_BASE = 1.72  # height where the quantity headings start
HEADING_LINES = 3
DOT = 0.1
GROUND_WIDTH = 5.0  # points
ARROW_INSET = 0.08
PICTURE_HEIGHT = 0.42  # height of a pictogram standing on the ground line, inches
PICTURE_HALF_WIDTH = 0.34  # room kept on each side of a pictogram for the arrows, inches
PICTURE_ARROW = 0.13  # height of the flow arrows above the ground line when stations are pictograms, inches
PICTURE_GLYPH = 0.3  # height of the glyph over a flow arrow, inches
PICTURE_ORDERS_GAP = 0.42  # from the top of the pictograms to the order arrows, inches
GLYPH_POINTS = 8.0
RING_LEAD_DROP = 0.3  # from the arrows to the lead word when stations are rings, clear of the glyph over the arrow


@dataclass(frozen=True, slots=True)
class Station:
    """One station of a chain.

    Attributes:
        name: Name of the station, written under its icon.
        icon: Name of a Bootstrap icon drawn in a ring; empty when ``picture`` is given.
        quantity: The quantity that the station places or receives, written over its dot; empty for none.
        unit: The unit of that quantity, under its name.
        picture: Name of a pictogram (``pweza.choices.PICTOGRAM_NAMES``) drawn standing on the ground line in place of
            the ring.
    """

    name: str
    icon: str = ""
    quantity: str = ""
    unit: str = ""
    picture: str = ""


def chain_layout(
    stations: Sequence[Station],
    *,
    width: float,
    goods: str = "goods",
    orders: str = "orders",
    lead: str = "",
    goods_icon: str | None = None,
    title: str | None = None,
    subtitle: str = "",
) -> Layout:
    """Lay stations out on a ground line, with a flow forward and a flow back over quantity headings.

    A station with a ``picture`` stands on the ground line and the forward arrows run low, between the pictograms,
    with the lead word on the row of names; any other station is an icon in a ring with the arrows through the rings.

    Args:
        stations: The stations from the source to the end, two to six.
        width: Width of the diagram, inches.
        goods: Name of the flow from left to right.
        orders: Name of the flow from right to left, written on its first arrow.
        lead: Word written between the stations, for example ``"lead time"``; none when empty.
        goods_icon: Name of a Bootstrap icon drawn over each forward arrow, such as ``"truck"``; none when ``None``.
        title: Heading of the diagram.
        subtitle: One line under the heading.

    Returns:
        The layout.

    Raises:
        ValueError: If the number of stations is not between two and six, or a name or quantity does not fit.

    Examples:
        >>> stations = [Station("Factory", picture="factory"), Station("Shop", picture="shop")]
        >>> layout = chain_layout(stations, width=5.0, goods_icon="truck")
        >>> len(layout.pictograms), len(layout.glyphs), len(layout.links)
        (2, 1, 1)
    """
    count = len(stations)
    if not MINIMUM_STATIONS <= count <= MAXIMUM_STATIONS:
        raise ValueError(f"a chain shows between {MINIMUM_STATIONS} and {MAXIMUM_STATIONS} stations, got {count}")
    slot = (width - 2 * MARGIN) / count
    check_words_fit([station.name for station in stations], slot, CAPTION_POINTS, "station")
    check_words_fit([station.quantity for station in stations], slot * 0.9, TITLE_POINTS, "quantity")
    for station in stations:
        if station.picture and station.picture not in PICTOGRAM_NAMES:
            raise ValueError(f"unknown pictogram {station.picture!r}; choose one of {', '.join(PICTOGRAM_NAMES)}")
        if not station.picture and not station.icon:
            raise ValueError(f"station {station.name!r} needs an icon or a picture")
    pictures = any(station.picture for station in stations)
    ground_y = NAME_ROW + GROUND_ROW
    goods_y = ground_y + (PICTURE_ARROW if pictures else GOODS_ROW)
    orders_y = ground_y + PICTURE_HEIGHT + PICTURE_ORDERS_GAP if pictures else ORDERS_ROW
    heading_y = orders_y + (HEADING_BASE - ORDERS_ROW)
    headings = any(station.quantity for station in stations)
    header = TITLE_SPACE if title else 0.0
    height = MARGIN + (heading_y + HEADING_LINES * CAPTION_LINE if headings else orders_y + 0.3) + header
    centres = [MARGIN + (index + 0.5) * slot for index in range(count)]
    labels: list[Label] = []
    badges: list[Badge] = []
    links: list[Link] = []
    glyphs: list[Glyph] = []
    pictograms: list[Pictogram] = []
    rules: list[Rule] = [Rule((MARGIN, ground_y), (width - MARGIN, ground_y), False, "grey", GROUND_WIDTH)]
    shapes: list[Shape] = []
    reach = PICTURE_HALF_WIDTH if pictures else BADGE_RADIUS
    for index, (station, centre) in enumerate(zip(stations, centres, strict=True)):
        if station.picture:
            pictograms.append(Pictogram((centre, ground_y + 0.02), station.picture, PICTURE_HEIGHT))
        else:
            badges.append(Badge((centre, goods_y), station.icon, "subject", False))
        labels.append(Label((centre, NAME_ROW), station.name, "ink", -3.0, True, "center", "center"))
        if index < count - 1:
            left, right = centre + reach + ARROW_INSET, centres[index + 1] - reach - ARROW_INSET
            middle = (left + right) / 2
            links.append(Link(((left, goods_y), (right, goods_y)), None if pictures else goods if index == 0 else None))
            if goods_icon:
                glyphs.append(Glyph((middle, ground_y + PICTURE_GLYPH), goods_icon, "ink", GLYPH_POINTS))
            if lead:
                lead_y = NAME_ROW if pictures else goods_y - RING_LEAD_DROP
                labels.append(Label((middle, lead_y), lead, "muted", -3.0, False, "center", "center"))
        if station.quantity:
            shapes.append(Shape("ellipse", (centre - DOT / 2, orders_y - DOT / 2, DOT, DOT), "subject", 0.0, False))
            rules.append(Rule((centre, orders_y + DOT / 2), (centre, heading_y - 0.04), True, "subject", 0.8))
            text = wrap_text(station.quantity, slot * 0.9, TITLE_POINTS)
            lift = CAPTION_LINE * 1.2 if station.unit else 0.0
            labels.append(Label((centre, heading_y + lift), text, "subject", -2.0, True, "center", "bottom"))
            if station.unit:
                labels.append(Label((centre, heading_y), station.unit, "muted", -3.0, False, "center", "bottom"))
        if index < count - 1 and station.quantity and stations[index + 1].quantity:
            flow = ((centres[index + 1] - DOT, orders_y), (centre + DOT, orders_y))
            links.append(Link(flow, orders if index == count - 2 else None))
    if pictures:
        labels.append(goods_name(centres, ground_y, goods))
    return Layout(
        (),
        tuple(links),
        width,
        round(height, 6),
        title,
        subtitle,
        labels=tuple(labels),
        badges=tuple(badges),
        rules=tuple(rules),
        shapes=tuple(shapes),
        glyphs=tuple(glyphs),
        pictograms=tuple(pictograms),
    )


def goods_name(centres: Sequence[float], ground_y: float, goods: str) -> Label:
    """The name of the forward flow, written over the last forward arrow and its glyph.

    Args:
        centres: The horizontal centre of each station.
        ground_y: Height of the ground line.
        goods: Name of the forward flow.

    Returns:
        The label.
    """
    middle = (centres[-2] + centres[-1]) / 2
    return Label((middle, ground_y + PICTURE_GLYPH + 0.14), goods, "muted", -3.0, False, "center", "center")
